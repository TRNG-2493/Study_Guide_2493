# try_mock.py - three requests to the mock Coupon API, so you can see how it answers (ready-made)
import os

import requests

from mock_api import start_mock

base_url, server = start_mock(os.environ.get("MOCK_BUG"))   # a bug mode, if MOCK_BUG is set
print("Mock Coupon API at", base_url)

response = requests.post(base_url + "/carts", json={"subtotal": "50.00"}, timeout=5)
print("POST /carts               ", response.status_code, response.json())
cart_id = response.json()["cart_id"]

response = requests.post(base_url + f"/carts/{cart_id}/coupon", json={"code": "SAVE10"}, timeout=5)
print("POST /carts/c1/coupon     ", response.status_code, response.json())

response = requests.post(base_url + f"/carts/{cart_id}/coupon", json={"code": "SAVE10"}, timeout=5)
print("POST /carts/c1/coupon again", response.status_code, response.json())

server.shutdown()
