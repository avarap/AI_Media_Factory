import os
import unittest
from unittest.mock import patch
from uuid import uuid4


@unittest.skipUnless(
    os.getenv("AMF_TEST_SERVICE"), "requires service dependencies and httpx"
)
class ApiTest(unittest.TestCase):
    def test_browser_session(self):
        from fastapi.testclient import TestClient
        from factory.api import app, COOKIE, TTL

        url = "/v1/session"
        token = "z" * 32
        headers = {"Authorization": "Bearer " + token}
        client = TestClient(app, headers={"X-AMF-Studio": "1"})
        with patch.dict(os.environ, {"AMF_API_TOKEN": token}), patch(
            "factory.api.db.recent", return_value=[]
        ):
            self.assertFalse(client.get(url).json()["connected"])
            self.assertEqual(client.post(url).status_code, 401)
            response = client.post(url, headers=headers)
            cookie = response.headers["set-cookie"]
            self.assertNotIn(token, cookie)
            for flag in ["HttpOnly", "SameSite=strict", f"Max-Age={TTL}", "Path=/v1"]:
                self.assertIn(flag, cookie)
            sid = client.cookies[COOKIE]
            self.assertTrue(client.get(url).json()["connected"])
            self.assertEqual(client.get("/v1/jobs").status_code, 200)
            other = TestClient(app, cookies={COOKIE: sid})
            self.assertEqual(other.delete(url).status_code, 403)
            self.assertEqual(other.get("/v1/jobs").status_code, 403)
            self.assertFalse(client.delete(url).json()["connected"])
            self.assertNotIn(COOKIE, client.cookies)
            other.headers["X-AMF-Studio"] = "1"
            self.assertEqual(other.get("/v1/jobs").status_code, 401)
            with patch("factory.api.monotonic", return_value=0):
                client.post(url, headers=headers)
            with patch("factory.api.monotonic", return_value=TTL):
                self.assertEqual(client.get("/v1/jobs").status_code, 401)
            client.delete(url)

    def test_auth_validation_and_enqueue(self):
        from fastapi.testclient import TestClient

        from factory.api import app

        client = TestClient(app)
        token = "a" * 32
        with patch.dict(os.environ, {"AMF_API_TOKEN": token}):
            self.assertEqual(
                client.post(
                    "/v1/jobs/render-demo", json={"idempotency_key": "test-key-1"}
                ).status_code,
                401,
            )
            headers = {"Authorization": "Bearer " + token}
            self.assertEqual(
                client.post(
                    "/v1/jobs/render-demo",
                    headers=headers,
                    json={"idempotency_key": "bad key"},
                ).status_code,
                422,
            )
            with patch(
                "factory.db.enqueue",
                return_value={"id": uuid4(), "state": "queued", "lease_token": uuid4()},
            ) as enqueue:
                response = client.post(
                    "/v1/jobs/render-demo",
                    headers=headers,
                    json={"idempotency_key": "test-key-1"},
                )
                self.assertEqual(response.status_code, 202)
                self.assertNotIn("lease_token", response.json())
                enqueue.assert_called_once_with("test-key-1")

    def test_workout_endpoint(self):
        from fastapi.testclient import TestClient

        from factory.api import app

        client = TestClient(app)
        token = "b" * 32
        payload = {"idempotency_key": "workout-demo"}
        with patch.dict(os.environ, {"AMF_API_TOKEN": token}):
            endpoint = "/v1/jobs/workout/"
            headers = {"Authorization": "Bearer " + token}
            self.assertEqual(
                client.post(endpoint + "fullbody", json=payload).status_code, 401
            )
            self.assertEqual(
                client.post(
                    endpoint + "other", headers=headers, json=payload
                ).status_code,
                422,
            )
            with patch(
                "factory.db.enqueue", return_value={"kind": "workout_fullbody"}
            ) as enqueue:
                self.assertEqual(
                    client.post(
                        endpoint + "fullbody", headers=headers, json=payload
                    ).status_code,
                    202,
                )
                enqueue.assert_called_once_with("workout-demo", "workout_fullbody")
                self.assertEqual(
                    client.post(
                        endpoint + "hombros", headers=headers, json=payload
                    ).status_code,
                    409,
                )

    def test_custom(self):
        from fastapi.testclient import TestClient

        from factory.api import app
        from factory.routines import Routine, compile_routine

        client = TestClient(app)
        token = "c" * 32
        payload = {
            "idempotency_key": "custom-studio-1",
            "recipe": {
                "title": "Piernas",
                "moves": ["squat", "bridge"],
                "work": 30,
                "rest": 10,
                "music": False,
            },
        }
        plan = compile_routine(Routine(**payload["recipe"]))
        self.assertEqual(plan["duration"], 520)
        self.assertEqual(plan["blocks"][-4]["seconds"], 40)
        path = "/v1/jobs/custom"
        with patch.dict(os.environ, {"AMF_API_TOKEN": token}):
            headers = {"Authorization": "Bearer " + token}
            self.assertEqual(client.post(path, json=payload).status_code, 401)
            with patch(
                "factory.db.enqueue",
                return_value={"kind": "workout_custom", "recipe": payload["recipe"]},
            ):
                self.assertEqual(
                    client.post(path, headers=headers, json=payload).status_code, 202
                )
            for updates in [
                {"moves": []},
                {"moves": ["squat"] * 13},
                {"moves": ["../bad"]},
                {"work": 12},
                {"title": "<script>"},
            ]:
                data = {**payload, "recipe": {**payload["recipe"], **updates}}
                self.assertEqual(
                    client.post(path, headers=headers, json=data).status_code, 422
                )

    def test_short_templates_and_enqueue(self):
        from fastapi.testclient import TestClient
        from factory.api import app
        from factory.short_jobs import ShortSelection, snapshot

        client = TestClient(app)
        token = "d" * 32
        headers = {"Authorization": "Bearer " + token}
        payload = {"idempotency_key":"short-web-1","recipe":{"template_id":"wall-cta-v1"}}
        recipe = snapshot(ShortSelection(template_id="wall-cta-v1"))
        with patch.dict(os.environ, {"AMF_API_TOKEN":token}):
            self.assertEqual(client.post("/v1/jobs/short",json=payload).status_code,401)
            self.assertEqual(client.get("/v1/jobs/short-templates",headers=headers).json()[0]["hud"],"minimal")
            with patch("factory.db.enqueue",return_value={"kind":"short_template","recipe":recipe}) as enqueue:
                self.assertEqual(client.post("/v1/jobs/short",headers=headers,json=payload).status_code,202)
                enqueue.assert_called_once_with("short-web-1","short_template",recipe)
                self.assertEqual(client.post("/v1/jobs/short",headers=headers,
                    json={**payload,"recipe":{"template_id":"../bad"}}).status_code,422)
            with patch("factory.db.enqueue",return_value={"kind":"workout_custom","recipe":{}}):
                self.assertEqual(client.post("/v1/jobs/short",headers=headers,json=payload).status_code,409)
