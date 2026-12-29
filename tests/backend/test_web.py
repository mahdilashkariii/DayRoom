"""Local HTTP regression tests for backend.web; provider calls are always mocked."""

import http.client
import json
import threading
import unittest
from unittest.mock import Mock, patch
from http.server import ThreadingHTTPServer

from backend import web
from backend import main as terminal_main


class FakeProviderError(Exception):
    pass


class FakeProviderTimeout(Exception):
    pass


class BackendHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._originals = {
            name: getattr(web, name, None)
            for name in ("host", "client", "model")
        }

    @classmethod
    def tearDownClass(cls):
        for name, value in cls._originals.items():
            setattr(web, name, value)

    def setUp(self):
        self.provider = Mock()
        self.provider.chat.completions.create.return_value = Mock(
            choices=[Mock(message=Mock(content="پاسخ آزمایشی"))]
        )
        web.client = self.provider
        web.model = "mock-model"
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), web.Page)
        self.port = self.server.server_address[1]
        web.host = f"127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def request(self, method="POST", path="/chat", payload=None, headers=None, raw_body=None):
        body = raw_body
        if body is None and payload is not None:
            body = json.dumps(payload).encode("utf-8")
        request_headers = {
            "Host": web.host,
            "Origin": "http://" + web.host,
            "Content-Type": "application/json",
        }
        if headers:
            request_headers.update(headers)
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        connection.request(method, path, body=body, headers=request_headers)
        response = connection.getresponse()
        data = response.read()
        result = (response.status, data, response.getheader("Content-Type"))
        connection.close()
        return result

    def decoded(self, response):
        return json.loads(response[1].decode("utf-8"))

    # Page routing and allowlist
    def test_homepage_served(self):
        status, body, mime = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Dayroom", body)
        self.assertTrue(mime.startswith("text/html"))

    def test_maryam_page_served(self):
        status, body, mime = self.request("GET", "/maryam")
        self.assertEqual(status, 200)
        self.assertIn(b"/maryam/chat", body)
        self.assertTrue(mime.startswith("text/html"))

    def test_office_page_served(self):
        status, body, mime = self.request("GET", "/office")
        self.assertEqual(status, 200)
        self.assertIn(b"Welcome to your office", body)
        self.assertTrue(mime.startswith("text/html"))

    def test_welcome_message_served(self):
        status, body, mime = self.request("GET", "/hello")
        self.assertEqual(status, 200)
        self.assertIsInstance(self.decoded((status, body, mime)), str)

    def test_unknown_get_route_rejected(self):
        self.assertEqual(self.request("GET", "/not-allowed")[0], 404)

    def test_path_traversal_route_rejected(self):
        self.assertEqual(self.request("GET", "/../README.md")[0], 404)

    def test_unknown_post_route_rejected(self):
        self.assertEqual(self.request("POST", "/other", payload=["hello"])[0], 404)

    # Valid conversation shapes and role ordering
    def test_single_user_message(self):
        status, body, _ = self.request(payload=["سلام"])
        self.assertEqual(status, 200)
        self.assertEqual(self.decoded((status, body, None)), "پاسخ آزمایشی")
        messages = self.provider.chat.completions.create.call_args.kwargs["messages"]
        self.assertEqual(messages[-1], {"role": "user", "content": "سلام"})

    def test_maryam_chat_uses_accountant_prompt_and_retrieved_law_context(self):
        with patch.object(
            web, "retrieve_law_context", return_value="ماده ۱۰ قانون آزمایشی — منبع: https://example.test"
        ) as retrieval:
            status, body, _ = self.request(
                path="/maryam/chat", payload=["تکلیف مالیاتی چیست؟"]
            )
        self.assertEqual(status, 200)
        retrieval.assert_called_once_with("تکلیف مالیاتی چیست؟")
        messages = self.provider.chat.completions.create.call_args.kwargs["messages"]
        self.assertIn("Maryam", messages[0]["content"])
        self.assertIn("ماده ۱۰ قانون آزمایشی", messages[0]["content"])
        self.assertEqual(messages[1]["content"], web.MARYAM_OPENING_MESSAGE)
        self.assertEqual(self.decoded((status, body, None)), "پاسخ آزمایشی")

    def test_three_message_conversation_roles_alternate(self):
        status, _, _ = self.request(payload=["u1", "a1", "u2"])
        self.assertEqual(status, 200)
        messages = self.provider.chat.completions.create.call_args.kwargs["messages"]
        self.assertEqual([m["role"] for m in messages[-3:]], ["user", "assistant", "user"])

    def test_twenty_one_message_conversation(self):
        payload = [f"m{i}" for i in range(21)]
        self.assertEqual(self.request(payload=payload)[0], 200)
        messages = self.provider.chat.completions.create.call_args.kwargs["messages"]
        self.assertEqual([m["content"] for m in messages[-21:]], payload)

    def test_long_history_is_truncated_to_last_twenty_one_in_role_order(self):
        payload = [f"m{i}" for i in range(31)]
        self.assertEqual(self.request(payload=payload)[0], 200)
        messages = self.provider.chat.completions.create.call_args.kwargs["messages"]
        retained = messages[-21:]
        self.assertEqual([m["content"] for m in retained], payload[-21:])
        self.assertEqual(retained[0]["role"], "user")
        self.assertEqual(
            [m["role"] for m in retained],
            ["user" if i % 2 == 0 else "assistant" for i in range(21)],
        )

    # Client-side validation: invalid input must never call the provider.
    def assert_bad_payload(self, payload):
        self.provider.reset_mock()
        response = self.request(payload=payload)
        self.assertEqual(response[0], 400)
        self.assertIsInstance(self.decoded(response), str)
        self.provider.chat.completions.create.assert_not_called()

    def test_empty_conversation_rejected(self):
        self.assert_bad_payload([])

    def test_even_length_conversation_rejected(self):
        self.assert_bad_payload(["user", "assistant"])

    def test_non_string_message_rejected(self):
        self.assert_bad_payload([123])

    def test_mixed_message_types_rejected(self):
        self.assert_bad_payload(["user", None, "user"])

    def test_empty_message_rejected(self):
        self.assert_bad_payload([""])

    def test_whitespace_only_message_rejected(self):
        self.assert_bad_payload(["  \t  "])

    def test_invalid_json_rejected(self):
        self.provider.reset_mock()
        response = self.request(raw_body=b'{"not": "an array"')
        self.assertEqual(response[0], 400)
        self.provider.chat.completions.create.assert_not_called()

    def test_non_array_json_rejected(self):
        self.assert_bad_payload({"messages": ["hello"]})

    def test_zero_content_length_rejected(self):
        response = self.request(headers={"Content-Length": "0"}, raw_body=b"")
        self.assertEqual(response[0], 400)
        self.provider.chat.completions.create.assert_not_called()

    def test_oversized_request_rejected_before_read_or_provider_call(self):
        response = self.request(
            headers={"Content-Length": str(web.MAX_REQUEST_BYTES + 1)},
            raw_body=b"x",
        )
        self.assertEqual(response[0], 413)
        self.provider.chat.completions.create.assert_not_called()

    # Provider response and error classification
    def test_empty_provider_response_is_502(self):
        self.provider.chat.completions.create.return_value = Mock(
            choices=[Mock(message=Mock(content="  "))]
        )
        self.assertEqual(self.request(payload=["hello"])[0], 502)

    def test_missing_provider_choices_is_502(self):
        self.provider.chat.completions.create.return_value = Mock(choices=[])
        self.assertEqual(self.request(payload=["hello"])[0], 502)

    def test_malformed_provider_response_is_502(self):
        self.provider.chat.completions.create.return_value = object()
        self.assertEqual(self.request(payload=["hello"])[0], 502)

    def test_provider_api_error_is_502_without_details(self):
        with patch.object(web, "APIError", FakeProviderError):
            self.provider.chat.completions.create.side_effect = FakeProviderError("SECRET PROVIDER BODY")
            status, body, _ = self.request(payload=["hello"])
        self.assertEqual(status, 502)
        self.assertNotIn(b"SECRET PROVIDER BODY", body)
        self.assertNotIn(b"system", body.lower())

    def test_provider_timeout_is_504(self):
        with patch.object(web, "APITimeoutError", FakeProviderTimeout):
            self.provider.chat.completions.create.side_effect = FakeProviderTimeout("timeout")
            self.assertEqual(self.request(payload=["hello"])[0], 504)

    def test_unexpected_provider_failure_is_502_without_details(self):
        self.provider.chat.completions.create.side_effect = RuntimeError("PRIVATE DETAIL")
        status, body, _ = self.request(payload=["hello"])
        self.assertEqual(status, 502)
        self.assertNotIn(b"PRIVATE DETAIL", body)

    # Existing request protections and status codes
    def test_rejected_host_is_403(self):
        self.assertEqual(self.request(headers={"Host": "evil.example"})[0], 403)
        self.provider.chat.completions.create.assert_not_called()

    def test_rejected_origin_is_403(self):
        self.assertEqual(self.request(headers={"Origin": "https://evil.example"})[0], 403)
        self.provider.chat.completions.create.assert_not_called()

    def test_unsupported_content_type_is_415(self):
        self.assertEqual(self.request(headers={"Content-Type": "text/plain"})[0], 415)
        self.provider.chat.completions.create.assert_not_called()

    def test_get_host_restriction_remains_active(self):
        self.assertEqual(self.request("GET", "/", headers={"Host": "evil.example"})[0], 403)


class StartupConfigurationTests(unittest.TestCase):
    def test_missing_configuration_fails_without_exposing_values(self):
        with patch.object(web, "load_dotenv"):
            with self.assertRaises(SystemExit) as raised:
                web.load_settings({})
        self.assertEqual(str(raised.exception), "تنظیمات backend/.env کامل نیست")

    def test_mock_configuration_builds_client_without_network_call(self):
        settings = ("test-key", "http://mock.invalid", "mock-model")
        factory = Mock(return_value=Mock())
        result = web.create_client(settings, client_factory=factory)
        self.assertIsNotNone(result)
        factory.assert_called_once_with(
            api_key="test-key",
            base_url="http://mock.invalid",
            timeout=45,
            max_retries=0,
        )

    def test_web_startup_initializes_local_server_with_mocked_provider(self):
        class FakeServer:
            def __init__(self):
                self.address = None
                self.handler = None
                self.started = False

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def serve_forever(self):
                self.started = True
                raise KeyboardInterrupt

        fake_server = FakeServer()
        environment = {
            "GAPGPT_API_KEY": "test-key",
            "GAPGPT_BASE_URL": "http://mock.invalid",
            "GAPGPT_MODEL": "mock-model",
        }
        with patch.object(web, "load_dotenv"), patch.dict("os.environ", environment, clear=True), \
             patch.object(web, "create_client", return_value=Mock()) as create_client, \
             patch.object(web, "ThreadingHTTPServer", side_effect=lambda address, handler: self._capture_server(fake_server, address, handler)), \
             patch.object(web.webbrowser, "open") as browser_open, \
             patch.object(web, "client", None), patch.object(web, "model", None), patch.object(web, "host", None):
            web.serve()
        create_client.assert_called_once()
        self.assertEqual(fake_server.address, ("127.0.0.1", 8765))
        self.assertIs(fake_server.handler, web.Page)
        self.assertTrue(fake_server.started)
        browser_open.assert_called_once_with("http://127.0.0.1:8765")

    @staticmethod
    def _capture_server(server, address, handler):
        server.address = address
        server.handler = handler
        return server

    def test_terminal_startup_with_mocked_configuration_makes_no_provider_request(self):
        environment = {
            "GAPGPT_API_KEY": "test-key",
            "GAPGPT_BASE_URL": "http://mock.invalid",
            "GAPGPT_MODEL": "mock-model",
        }
        provider = Mock()
        with patch.object(terminal_main, "load_dotenv"), patch.dict("os.environ", environment, clear=True), \
             patch.object(terminal_main, "OpenAI", return_value=provider) as openai_factory, \
             patch("builtins.input", side_effect=["خروج"]):
            terminal_main.main()
        openai_factory.assert_called_once_with(
            api_key="test-key",
            base_url="http://mock.invalid",
            max_retries=0,
            timeout=45.0,
        )
        provider.chat.completions.create.assert_not_called()

    def test_terminal_startup_handles_missing_configuration(self):
        with patch.object(terminal_main, "load_dotenv"), patch.dict("os.environ", {}, clear=True), \
             patch.object(terminal_main, "OpenAI") as openai_factory:
            terminal_main.main()
        openai_factory.assert_not_called()

    def test_frontend_paths_resolve_from_repository(self):
        self.assertTrue((web.FRONTEND_DIR / "home.html").is_file())
        self.assertTrue((web.FRONTEND_DIR / "Dayroom.html").is_file())


if __name__ == "__main__":
    unittest.main()
