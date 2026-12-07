"""Load test for ShopBot's /chat endpoint (Week 10 Day 4).

    python server.py --fake                                    # terminal 1
    locust -f locustfile.py --headless -u 20 -r 5 -t 1m \
           --host http://127.0.0.1:8765 --csv results         # terminal 2

With --fake you measure the harness and ShopBot's own code, not a real model.
Point --host at a test deployment with a real model to measure real latency.
"""

from locust import HttpUser, between, task

QUESTIONS = ["How long do I have to return something?",
             "Do you ship to Canada?",
             "Where is order 12345?"]


class ChatUser(HttpUser):
    wait_time = between(1, 3)          # a real customer pauses between messages

    @task
    def short_conversation(self):
        history = []
        for question in QUESTIONS:
            with self.client.post("/chat", json={"message": question, "history": history},
                                  catch_response=True, name="/chat") as response:
                if response.status_code != 200:
                    response.failure(f"HTTP {response.status_code}")
                    return
                reply = response.json()
                if not reply.get("reply"):
                    response.failure("Empty reply")
                    return
            history += [{"role": "user", "content": question},
                        {"role": "assistant", "content": reply["reply"]}]
