# Hands-on Learning Guide: Build and Test a Python MCP Calculator (SDK 2.x)

This guide walks through the work completed: creating a Python
calculator, exposing it as an MCP server, testing it with MCP Inspector
and automated tests, and connecting it to Claude Code.

> **SDK version:** This guide targets the MCP Python SDK 2.x API. The
> older `FastMCP` import belongs to v1-style examples. For this guide,
> use `MCPServer` from `mcp.server.mcpserver`.

## Introduction: What is MCP?

### Definition

The **Model Context Protocol (MCP)** is an open standard that defines
how AI applications connect to external tools, data, and services. It
was introduced by Anthropic in November 2024 and is now supported by
many AI clients and developer tools.

A common analogy: **MCP is like a USB-C port for AI applications.** Any
device with a USB-C port can use any USB-C accessory. In the same way,
any MCP-compatible AI application can use any MCP server, without
custom integration code for each pairing.

### What problem does it solve?

A large language model on its own can only work with the text in its
prompt. To be useful in real work it needs to read files, query
databases, call APIs, and take actions. Before MCP, each AI application
had to build its own integration for each tool:

``` text
Without MCP: every app integrates every tool separately (N x M)

  App A ──┬── GitHub         App B ──┬── GitHub
          ├── Database               ├── Database
          └── Calculator             └── Calculator

With MCP: each app implements MCP once, each tool implements MCP once (N + M)

  App A ──┐                ┌── GitHub server
  App B ──┼──── MCP ───────┼── Database server
  App C ──┘                └── Calculator server
```

With MCP, a tool author writes a server once, and it works in every
MCP-compatible host.

### What does MCP do?

MCP standardizes three things:

1.  **Discovery** – a client can ask a server what it offers (its
    tools, resources, and prompts), including names, descriptions, and
    input schemas.
2.  **Invocation** – a client can call a tool or read a resource using
    a well-defined request and response format.
3.  **Communication** – messages use JSON-RPC 2.0 over a defined
    transport (STDIO or Streamable HTTP).

The AI model never talks to the server directly. The model decides
*what* it wants to do (for example, "call `add_numbers` with 125 and
375"); the host and its MCP client carry out the request and return the
result to the model.

### Architecture: host, client, and server

``` text
┌──────────────────────────── Host (e.g. Claude Code) ───────────────────┐
│                                                                        │
│   AI model  <──>  MCP client 1  <── STDIO ──>  Calculator server       │
│                   MCP client 2  <── HTTP  ──>  Remote API server       │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
```

-   **Host** – the AI application the user interacts with (Claude Code,
    Claude Desktop, an IDE assistant). It manages the model, the user's
    permissions, and one or more MCP clients.
-   **Client** – a connector inside the host. Each client keeps a
    one-to-one connection with a single server.
-   **Server** – a program that exposes capabilities. It can run locally
    (as in this guide) or remotely.

### What a server can offer: the three primitives

  -----------------------------------------------------------------------
  Primitive     Controlled by   Purpose                Example
  ------------- --------------- ---------------------- ------------------
  **Tools**     Model           Actions or functions   `add_numbers(a, b)`
                                the model can call

  **Resources** Application     Read-only data the     A file, a DB row,
                                host can load into     calculation history
                                context

  **Prompts**   User            Reusable prompt        "Explain this
                                templates the user     calculation step
                                can select             by step"
  -----------------------------------------------------------------------

Clients can also offer features back to servers, such as **sampling**
(the server asks the host's model to generate text), **roots** (which
folders the server may work in), and **elicitation** (the server asks
the user for more input). This guide does not use them.

### Transports

  -----------------------------------------------------------------------
  Transport          How it works                      Typical use
  ------------------ --------------------------------- ------------------
  **STDIO**          Host launches the server as a     Local tools on
                     child process and exchanges       your machine
                     messages over stdin/stdout

  **Streamable       Server runs as a web service;     Remote or shared
  HTTP**             client sends HTTP requests and    servers
                     may receive streamed responses
  -----------------------------------------------------------------------

This guide uses STDIO.

### Lifecycle of an MCP session

1.  **Initialize** – the client connects and both sides exchange
    protocol versions and capabilities.
2.  **Discover** – the client calls `tools/list` (and `resources/list`,
    `prompts/list`) to learn what the server offers.
3.  **Use** – the client calls `tools/call` when the model chooses a
    tool, and returns the result to the model.
4.  **Shut down** – the connection closes when the host exits.

Example tool call message (JSON-RPC):

``` json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "add_numbers",
    "arguments": { "a": 125, "b": 375 }
  }
}
```

Example response:

``` json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "content": [{ "type": "text", "text": "500.0" }],
    "structuredContent": { "result": 500.0 },
    "isError": false
  }
}
```

### Why it matters

-   **Reuse** – write a tool once, use it from any MCP host.
-   **Separation of concerns** – the model reasons; the server does the
    actual work with real systems.
-   **Discoverability** – tools describe themselves, so the model knows
    what is available and how to call it.
-   **Control** – the host decides which servers are connected and can
    ask the user before a tool runs.

### Security considerations

An MCP server runs code and can access whatever its process can access.
Only install servers you trust, prefer least-privilege access, and
review what a tool does before allowing it. Tool descriptions and tool
output are data supplied by the server, so a malicious server could try
to mislead the model; hosts guard against this with permission prompts.

### How this guide fits

In this guide you build a **server** that exposes four **tools** over
the **STDIO** transport, test it with **MCP Inspector** (acting as a
client), and connect it to **Claude Code** (the host). Section 8 recaps
the terminology once you have seen it in practice.

## 1. Prerequisites

Install:

-   Python 3.11 or newer
-   Node.js (includes `npm` and `npx`) for MCP Inspector
-   Claude Code (optional, for the final integration step)

Check installations:

``` bash
python --version
node --version
npm --version
```

On Windows, if `python` is not recognized, try `py --version`.

## 2. Create the project folder

``` bash
mkdir calculator-mcp
cd calculator-mcp
```

Final project structure:

``` text
calculator-mcp/
├── .venv/
├── calculator.py
├── mcp_server.py
├── test_calculator.py
├── test_mcp_server.py
└── requirements.txt
```

## 3. Create and activate a virtual environment

A virtual environment keeps this project's Python packages separate from
other projects.

**Windows PowerShell:**

``` powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt:

``` cmd
.venv\Scripts\activate.bat
```

**Windows Command Prompt:**

``` cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

**macOS / Linux:**

``` bash
python3 -m venv .venv
source .venv/bin/activate
```

When active, the terminal prompt usually begins with `(.venv)`. Activate
it again whenever you open a new terminal for this project.

Upgrade pip:

``` bash
python -m pip install --upgrade pip
```

## 4. Install the required Python packages

``` bash
python -m pip install "mcp[cli]" pytest anyio
```

  Package      Purpose
  ------------ -------------------------------
  `mcp[cli]`   MCP Python SDK and CLI extras
  `pytest`     Runs automated tests
  `anyio`      Async test support

Save the installed dependencies:

``` bash
python -m pip freeze > requirements.txt
```

Reinstall them later in a fresh environment:

``` bash
python -m pip install -r requirements.txt
```

Check the MCP SDK version:

``` bash
python -m pip show mcp
```

Confirm it is version 2.x and that Python is 3.11 or newer.

## 5. Create `calculator.py`

This module contains ordinary Python functions. It does not depend on
MCP.

``` python
def add(a: float, b: float) -> float:
    return a + b


def subtract(a: float, b: float) -> float:
    return a - b


def multiply(a: float, b: float) -> float:
    return a * b


def divide(a: float, b: float) -> float:
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b
```

Keeping the calculation logic separate makes it reusable and easy to
unit-test.

## 6. Unit-test the calculator

Create `test_calculator.py`:

``` python
import pytest
from calculator import add, subtract, multiply, divide


def test_add():
    assert add(10, 5) == 15


def test_subtract():
    assert subtract(10, 5) == 5


def test_multiply():
    assert multiply(10, 5) == 50


def test_divide():
    assert divide(10, 5) == 2


def test_divide_by_zero():
    with pytest.raises(ValueError, match="Cannot divide by zero"):
        divide(10, 0)
```

Run:

``` bash
python -m pytest -v test_calculator.py
```

Expected: five tests pass. These are **unit tests** because they test
Python functions directly, without an MCP client or server connection.

## 7. Create the MCP server: `mcp_server.py`

Create this file:

``` python
from mcp.server.mcpserver import MCPServer

from calculator import add, subtract, multiply, divide

mcp = MCPServer("Calculator")


@mcp.tool()
def add_numbers(a: float, b: float) -> float:
    """Add two numbers."""
    return add(a, b)


@mcp.tool()
def subtract_numbers(a: float, b: float) -> float:
    """Subtract the second number from the first."""
    return subtract(a, b)


@mcp.tool()
def multiply_numbers(a: float, b: float) -> float:
    """Multiply two numbers."""
    return multiply(a, b)


@mcp.tool()
def divide_numbers(a: float, b: float) -> float:
    """Divide the first number by the second."""
    return divide(a, b)


if __name__ == "__main__":
    mcp.run(transport="stdio")
```

### Understand the important lines

-   `MCPServer("Calculator")` creates the MCP server.
-   `@mcp.tool()` registers the decorated function as an MCP tool.
-   Function names, type hints, and docstrings help clients understand
    the tools. The docstring becomes the tool's description that the AI
    model reads; an ordinary `#` comment is not sent to clients.
-   `mcp.run(transport="stdio")` starts the server using standard
    input/output.

The important SDK 2.x import is:

``` python
from mcp.server.mcpserver import MCPServer
```

Older v1 examples used `FastMCP`, which caused the import error
encountered earlier.

### Start the server

With `.venv` activated:

``` bash
python mcp_server.py
```

A STDIO server may appear to do nothing because it is waiting for an MCP
client. This is normal. Do not type calculator expressions into this
terminal. Stop it with `Ctrl+C` when needed.

**STDIO tip:** Do not use ordinary `print()` calls for debugging.
Standard output carries MCP protocol messages. Use logging to standard
error if diagnostics are needed.

## 8. MCP concepts and terminology

  -----------------------------------------------------------------------
  Term                                Meaning
  ----------------------------------- -----------------------------------
  Host                                The AI application the user
                                      interacts with, such as Claude Code

  Client                              The MCP component in the host that
                                      connects to a server

  Server                              The program that exposes tools,
                                      resources, or prompts

  Tool                                An operation a client can invoke,
                                      such as `add_numbers`

  Resource                            Data a server makes available for
                                      clients to read

  Prompt                              A reusable prompt template provided
                                      by a server

  Transport                           The communication method between
                                      client and server

  STDIO                               A transport using standard
                                      input/output, commonly used for
                                      local servers

  Streamable HTTP                     An HTTP-based MCP transport

  JSON-RPC                            The message protocol format used by
                                      MCP
  -----------------------------------------------------------------------

This calculator currently exposes tools only. It does not define
resources or prompts.

## 9. Test with MCP Inspector

MCP Inspector is a graphical tool for connecting to an MCP server,
discovering its tools, and invoking them.

### 9.1 Start Inspector

Open a **second terminal** in the project folder. Run:

``` bash
npx -y @modelcontextprotocol/inspector
```

Inspector prints a local URL. Open it in your browser. If `npx` is not
recognized, install Node.js and reopen the terminal.

### 9.2 Configure the server connection

Choose the **STDIO** transport.

  Field               Value
  ------------------- -------------------------------------------------------
  Command             Absolute path to the Python executable inside `.venv`
  Arguments           Absolute path to `mcp_server.py`
  Working directory   The `calculator-mcp` project folder

Windows example:

``` text
Command:
C:\path\to\calculator-mcp\.venv\Scripts\python.exe

Arguments:
C:\path\to\calculator-mcp\mcp_server.py

Working directory:
C:\path\to\calculator-mcp
```

macOS/Linux Python executable example:

``` text
/path/to/calculator-mcp/.venv/bin/python
```

Using the virtual environment's Python ensures Inspector runs the server
with this project's installed packages. Click **Connect**.

### 9.3 Discover and invoke tools

In Inspector, open the **Tools** section. You should see:

-   `add_numbers`
-   `subtract_numbers`
-   `multiply_numbers`
-   `divide_numbers`

Try these test cases:

  Tool                   `a`   `b`   Expected result
  -------------------- ----- ----- -----------------
  `add_numbers`          100   200               300
  `subtract_numbers`     100    40                60
  `multiply_numbers`      10    20               200
  `divide_numbers`       100     4                25
  `divide_numbers`       100     0             Error

The final case should report a tool error because division by zero is
rejected.

### What does Inspector test?

Inspector acts as an MCP client. It connects to the server, discovers
available tools, and sends tool-call requests. This is an **MCP protocol
test**, not just a test of the underlying arithmetic.

## 10. Automated MCP client tests

Inspector is useful for manual testing. You can also automate tool
discovery and calls with the SDK's in-memory client interface.

Create `test_mcp_server.py`:

``` python
import pytest
from mcp import Client

from mcp_server import mcp


@pytest.mark.anyio
async def test_tool_discovery():
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.list_tools()
        names = {tool.name for tool in result.tools}

        assert names == {
            "add_numbers",
            "subtract_numbers",
            "multiply_numbers",
            "divide_numbers",
        }


@pytest.mark.anyio
async def test_add_tool():
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool(
            "add_numbers",
            {"a": 100, "b": 200},
        )
        assert result.structured_content["result"] == 300


@pytest.mark.anyio
async def test_divide_tool():
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool(
            "divide_numbers",
            {"a": 100, "b": 4},
        )
        assert result.structured_content["result"] == 25
```

Run:

``` bash
python -m pytest -v test_mcp_server.py
```

These tests exercise tool discovery and calls through an in-memory MCP
client/server connection. They do not replace Inspector's
separate-process STDIO test.

## 11. Connect to Claude Code

Do this after the Inspector tests work. Make sure Claude Code is
installed and that the `claude` command works.

Register the server using absolute paths.

**Windows example:**

``` bash
claude mcp add --transport stdio calculator -- "C:/path/to/calculator-mcp/.venv/Scripts/python.exe" "C:/path/to/calculator-mcp/mcp_server.py"
```

**macOS/Linux example:**

``` bash
claude mcp add --transport stdio calculator -- "/path/to/calculator-mcp/.venv/bin/python" "/path/to/calculator-mcp/mcp_server.py"
```

Check registration:

``` bash
claude mcp list
claude mcp get calculator
```

If command syntax differs in your installed Claude Code version, check
its current MCP documentation or run:

``` bash
claude mcp add --help
```

Try these prompts in Claude Code:

1.  "What calculator tools are available?"
2.  "Use the calculator tool to add 125 and 375."
3.  "Multiply 18 by 24 using the calculator tool."
4.  "Divide 144 by 12 using the calculator tool."
5.  "Try dividing 10 by 0 and explain the error."

Confirm that Claude actually invokes the calculator tools. A correct
arithmetic answer without a tool call does not prove MCP integration is
working.

## 12. Testing recap

  ------------------------------------------------------------------------------------------
  Test type               What it checks          How
  ----------------------- ----------------------- ------------------------------------------
  Unit tests              Calculator functions    `python -m pytest -v test_calculator.py`

  MCP Inspector           STDIO connection, tool  Inspector Tools panel
                          discovery, tool         
                          invocation              

  Automated MCP client    Tool discovery and      `python -m pytest -v test_mcp_server.py`
  tests                   calls through the SDK   
                          client                  

  AI integration test     Whether Claude can      Claude Code
                          discover and use the    
                          tools                   
  ------------------------------------------------------------------------------------------

Each layer proves something different. Passing unit tests alone does not
prove the MCP server works; passing Inspector tests does not
automatically prove Claude Code is configured correctly.

## 13. Troubleshooting

### `No module named 'mcp.server.fastmcp'`

You are running v1-style code with the v2 SDK. Use:

``` python
from mcp.server.mcpserver import MCPServer
```

### `No module named 'mcp'`

Activate `.venv`, then install:

``` bash
python -m pip install "mcp[cli]" pytest anyio
```

### Inspector cannot start the server

Check that:

-   Inspector's command points to the `.venv` Python executable.
-   Its argument points to the correct `mcp_server.py`.
-   The working directory is the project folder.
-   The MCP package is installed in that virtual environment.
-   The server does not print debug messages to standard output.

### Tools do not appear in Inspector

Check that the server starts without import errors, each tool has
`@mcp.tool()`, and Inspector is configured for STDIO.

### `npx` is not recognized

Install Node.js, reopen the terminal, and check:

``` bash
node --version
npm --version
npx --version
```

### Claude Code does not show the server

Check registration and paths:

``` bash
claude mcp list
claude mcp get calculator
```

## 14. Completion checklist

-   [ ] Installed Python 3.11 or newer.
-   [ ] Created the `calculator-mcp` project folder.
-   [ ] Created and activated `.venv`.
-   [ ] Installed `mcp[cli]`, `pytest`, and `anyio` inside `.venv`.
-   [ ] Saved dependencies in `requirements.txt`.
-   [ ] Created `calculator.py`.
-   [ ] Created and passed `test_calculator.py`.
-   [ ] Created `mcp_server.py` using the SDK 2.x `MCPServer` API.
-   [ ] Started the server with STDIO.
-   [ ] Connected using MCP Inspector.
-   [ ] Discovered all four tools.
-   [ ] Tested successful calculations and division by zero.
-   [ ] Created and ran `test_mcp_server.py`.
-   [ ] Registered the server with Claude Code.
-   [ ] Confirmed Claude Code can invoke the calculator tools.

## 15. Suggested next exercises

1.  Add `power` and `square_root` tools.
2.  Add input validation and clearer error messages.
3.  Add an MCP resource, such as read-only calculation history.
4.  Add a reusable MCP prompt.
5.  Explore Streamable HTTP transport.
6.  Learn how to configure and secure MCP servers for use beyond local
    development.

**You have built a basic MCP server, tested its Python logic, tested its
MCP interface, and prepared it for an AI client integration.**
