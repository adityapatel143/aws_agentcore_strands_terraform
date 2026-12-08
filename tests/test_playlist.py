"""Offline tests: every AWS-facing call is mocked; nothing reaches AWS."""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from botocore.session import get_session
from botocore.validate import validate_parameters
from starlette.testclient import TestClient

from episode01_runtime import main as runtime
from episode02_memory import inspect_memory
from episode03_mcp_gateway import auth, lambda_function
from episode04_harness import invoke as harness
from episode05_observability import invoke_runtime
from shared import cli, config, memory

SESSION_HEADER = "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id"
SERVICE = get_session().get_service_model("bedrock-agentcore")
REPO = Path(__file__).resolve().parents[1]


def assert_valid_request(operation: str, request: dict) -> None:
    validate_parameters(request, SERVICE.operation_model(operation).input_shape)


class IsolatedConfig(unittest.TestCase):
    """Point config at an empty temp folder so a developer's .env never leaks in."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        patcher = patch.object(config, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        runtime._sessions.clear()
        patcher = patch.object(runtime, "Agent")
        self.agent_cls = patcher.start()
        self.addCleanup(patcher.stop)
        self.agent_cls.return_value.return_value = "hello"
        self.client = TestClient(runtime.app)

    def test_rejects_invalid_prompts_with_400(self):
        for payload in ({}, {"prompt": "  "}, {"prompt": 1}, {"prompt": "x" * 10_001}):
            with self.subTest(payload=str(payload)[:40]):
                response = self.client.post("/invocations", json=payload)
                self.assertEqual(response.status_code, 400)
        self.agent_cls.assert_not_called()

    def test_reuses_agent_within_a_session_only(self):
        for session in ("a" * 33, "a" * 33, "b" * 33):
            response = self.client.post(
                "/invocations", json={"prompt": " hi "}, headers={SESSION_HEADER: session}
            )
            self.assertEqual(response.json(), {"response": "hello"})
        self.assertEqual(self.agent_cls.call_count, 2)
        self.agent_cls.return_value.assert_called_with("hi")


class ConfigTests(IsolatedConfig):
    def test_precedence_shell_then_dotenv_then_generated(self):
        (self.root / ".env").write_text("BEDROCK_MODEL_ID=from-dotenv\nRUNTIME_ARN=from-dotenv\n")
        (self.root / ".env.memory").write_text(
            "AWS_REGION=us-west-2\nAGENTCORE_MEMORY_ID=mem-1\nRUNTIME_ARN=generated\n"
        )
        with patch.dict(os.environ, {"AWS_REGION": "us-west-2", "BEDROCK_MODEL_ID": "shell"}, clear=True):
            config.load()
            self.assertEqual(os.environ["BEDROCK_MODEL_ID"], "shell")
            self.assertEqual(os.environ["RUNTIME_ARN"], "from-dotenv")
            self.assertEqual(os.environ["AGENTCORE_MEMORY_ID"], "mem-1")

    def test_region_mismatch_with_terraform_output_is_reported(self):
        (self.root / ".env.gateway").write_text("AWS_REGION=us-east-1\n")
        with patch.dict(os.environ, {"AWS_REGION": "us-west-2"}, clear=True), \
                self.assertRaisesRegex(config.ConfigError, "us-east-1"):
            config.load()

    def test_missing_setting_names_the_variable(self):
        with patch.dict(os.environ, {}, clear=True), \
                self.assertRaisesRegex(config.ConfigError, "HARNESS_ARN"):
            config.require("HARNESS_ARN")


class CliTests(unittest.TestCase):
    def test_interactive_chat_until_exit(self):
        asked = []
        with patch("builtins.input", side_effect=["first", "", "exit"]), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            cli.chat(lambda text: asked.append(text) or "ok", None)
        self.assertEqual(asked, ["first"])
        self.assertIn("Agent: ok", out.getvalue())

    def test_config_error_exits_with_short_message(self):
        def broken():
            raise config.ConfigError("RUNTIME_ARN is not set")

        with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as exited:
            cli.run(broken)
        self.assertEqual(exited.exception.code, 2)
        self.assertIn("RUNTIME_ARN", err.getvalue())


class MemoryTests(unittest.TestCase):
    @patch.dict(os.environ, {"AGENTCORE_MEMORY_ID": "memory-123", "AWS_REGION": "us-west-2"})
    def test_actor_scoped_namespaces_match_terraform(self):
        with patch.object(memory, "AgentCoreMemorySessionManager") as manager:
            memory.memory_session("alice", "session-1")
        memory_config, region = manager.call_args.args
        self.assertEqual((memory_config.actor_id, region), ("alice", "us-west-2"))
        self.assertEqual(
            set(memory_config.retrieval_config),
            {"/users/alice/facts/", "/summaries/alice/session-1/"},
        )
        terraform = (REPO / "infra/memory/main.tf").read_text()
        self.assertIn('"/users/{actorId}/facts/"', terraform)
        self.assertIn('"/summaries/{actorId}/{sessionId}/"', terraform)

    def test_rejects_namespace_injection(self):
        for actor, session in (("../bob", "s1"), ("alice", "s/other"), ("", "s1")):
            with self.subTest(actor=actor, session=session), self.assertRaises(ValueError):
                memory.memory_session(actor, session)

    def test_inspect_lists_by_path_prefix_and_limits_results(self):
        client = MagicMock()
        page = {"memoryRecordSummaries": [{"content": {"text": f"fact {i}"}} for i in range(15)]}
        client.get_paginator.return_value.paginate.return_value = [page, page]
        records = inspect_memory.list_records(client, "PlaylistMemory-abcdefghij", "/users/alice/facts/")
        self.assertEqual(len(records), 20)
        request = client.get_paginator.return_value.paginate.call_args.kwargs
        assert_valid_request("ListMemoryRecords", request)
        self.assertEqual(request["namespacePath"], "/users/alice/facts/")


class GatewayTests(unittest.TestCase):
    def test_lambda_routes_by_gateway_tool_name(self):
        context = SimpleNamespace(
            client_context=SimpleNamespace(custom={"bedrockAgentCoreToolName": "catalog___lookup_topic"})
        )
        self.assertEqual(lambda_function.lambda_handler({"topic": " MEMORY "}, context)["topic"], "memory")
        self.assertEqual(
            lambda_function.lambda_handler({"topic": "unknown"}, context)["description"], "Topic not found."
        )
        with self.assertRaises(ValueError):
            lambda_function.lambda_handler({"topic": ""}, context)

    def test_requires_https_urls(self):
        for url in ("http://gateway/mcp", "https://user:pw@gateway/mcp", "gateway/mcp"):
            with self.subTest(url=url), self.assertRaises(config.ConfigError):
                auth.require_https("GATEWAY_URL", url)

    @patch.dict(os.environ, {"AWS_REGION": "us-west-2"})
    def test_client_credentials_token_is_fetched_once_and_cached(self):
        token_response = MagicMock()
        token_response.json.return_value = {"access_token": "tok-1", "expires_in": 3600}
        cognito = MagicMock()
        cognito.describe_user_pool_client.return_value = {"UserPoolClient": {"ClientSecret": "s3cret"}}
        credentials = auth.ClientCredentialsAuth(
            "https://example.auth.us-west-2.amazoncognito.com/oauth2/token", "client", "pool", "api/tools"
        )
        with patch.object(auth.boto3, "client", return_value=cognito), \
                patch.object(auth.httpx, "post", return_value=token_response) as post:
            request = next(credentials.auth_flow(auth.httpx.Request("POST", "https://gw/mcp")))
            credentials.token()
        self.assertEqual(request.headers["Authorization"], "Bearer tok-1")
        post.assert_called_once()
        self.assertEqual(post.call_args.kwargs["auth"], ("client", "s3cret"))
        self.assertEqual(post.call_args.kwargs["data"]["grant_type"], "client_credentials")

    @patch.dict(os.environ, {"GATEWAY_BEARER_TOKEN": "byo"})
    def test_bring_your_own_token_skips_cognito(self):
        self.assertIsInstance(auth.gateway_auth(), auth.StaticTokenAuth)

    def test_terraform_tool_matches_lambda_and_harness_selector(self):
        terraform = (REPO / "infra/gateway/main.tf").read_text()
        harness_yaml = (REPO / "episode04_harness/harness.yaml").read_text()
        self.assertIn('name               = "catalog"', terraform)
        self.assertIn('name        = "lookup_topic"', terraform)
        self.assertIn("@catalog/catalog___lookup_topic", harness_yaml)


class HarnessTests(IsolatedConfig):
    def test_stream_text_and_failures(self):
        ok = [
            {"contentBlockDelta": {"delta": {"text": "hello"}}},
            {"messageStop": {"stopReason": "tool_use"}},
            {"contentBlockDelta": {"delta": {"text": " world"}}},
            {"messageStop": {"stopReason": "end_turn"}},
        ]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            harness.print_stream(ok)
        self.assertEqual(out.getvalue(), "hello world\n")
        for stream in (
            [{"runtimeClientError": {"message": "failed"}}],
            [{"messageStop": {"stopReason": "max_iterations_exceeded"}}],
            [],
        ):
            with self.subTest(stream=stream), contextlib.redirect_stdout(io.StringIO()), \
                    self.assertRaises(RuntimeError):
                harness.print_stream(stream)

    def test_request_matches_service_model(self):
        env = {
            "HARNESS_ARN": "arn:aws:bedrock-agentcore:us-west-2:123456789012:harness/example-1234567890",
            "AWS_REGION": "us-west-2",
        }
        argv = ["invoke", "--actor", "learner1", "--prompt", "hello"]
        with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", argv), \
                patch.object(harness.boto3, "client") as client, \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            client.return_value.invoke_harness.return_value = {
                "stream": [{"messageStop": {"stopReason": "end_turn"}}]
            }
            harness.main()
        request = client.return_value.invoke_harness.call_args.kwargs
        assert_valid_request("InvokeHarness", request)
        self.assertEqual(request["actorId"], "learner1")


class ObservabilityTests(IsolatedConfig):
    def test_repeated_calls_share_one_session(self):
        env = {
            "RUNTIME_ARN": "arn:aws:bedrock-agentcore:us-west-2:123456789012:runtime/example-1234567890",
            "AWS_REGION": "us-west-2",
        }
        argv = ["invoke_runtime", "--prompt", "hello", "--repeat", "3"]
        with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", argv), \
                patch.object(invoke_runtime.boto3, "client") as client, \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
            client.return_value.invoke_agent_runtime.side_effect = lambda **_: {
                "response": io.BytesIO(b'{"response":"hi"}')
            }
            invoke_runtime.main()
        calls = client.return_value.invoke_agent_runtime.call_args_list
        self.assertEqual(len(calls), 3)
        self.assertEqual(len({call.kwargs["runtimeSessionId"] for call in calls}), 1)
        assert_valid_request("InvokeAgentRuntime", calls[0].kwargs)
        self.assertEqual(json.loads(calls[0].kwargs["payload"]), {"prompt": "hello"})
        self.assertIn("warm_median_ms", err.getvalue())


if __name__ == "__main__":
    unittest.main()
