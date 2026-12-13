"""Provided tool (optional): the same load test with Locust, the standard Python load-testing tool.

    pip install locust==2.47.0         (00-setup/week-10.md)
    cd ..\shopbot ; python server.py                                 terminal 1 (the fake model)
    locust -f tools/locustfile.py --headless -u 20 -r 5 -t 30s --host http://127.0.0.1:8765   terminal 2
"""
from locust import HttpUser, between, task

QUESTIONS = ["How long do I have to return something?", "Do you ship to Canada?", "Where is order 12345?"]


class ChatUser(HttpUser):
    wait_time = between(1, 3)          # a real customer pauses between messages

    @task
    def short_conversation(self):
        history = []
        for question in QUESTIONS:
            with self.client.post("/chat", json={"message": question, "history": history},
                                  catch_response=True, name="/chat") as response:
                if response.status_code != 200 or not response.json().get("reply"):
                    response.failure(f"HTTP {response.status_code} or empty reply")
                    return
                reply = response.json()["reply"]
            history += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]
