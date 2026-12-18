# ========= Copyright 2023-2026 @ CAMEL-AI.org. All Rights Reserved. =========
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# ========= Copyright 2023-2026 @ CAMEL-AI.org. All Rights Reserved. =========
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from camel.toolkits.context_dev_toolkit import ContextDevToolkit


@pytest.fixture
def context_dev_toolkit():
    with patch("context.dev.ContextDev"):
        return ContextDevToolkit(api_key="test-key")


def test_init_missing_api_key(monkeypatch):
    monkeypatch.delenv("CONTEXT_DEV_API_KEY", raising=False)

    with pytest.raises(ValueError):
        ContextDevToolkit()


def test_init_reads_api_key_from_env(monkeypatch):
    monkeypatch.setenv("CONTEXT_DEV_API_KEY", "env-key")

    with patch("context.dev.ContextDev") as client:
        ContextDevToolkit()

    client.assert_called_once_with(api_key="env-key")


def test_init_passes_timeout_to_client():
    with patch("context.dev.ContextDev") as client:
        ContextDevToolkit(api_key="test-key", timeout=10)

    client.assert_called_once_with(api_key="test-key", timeout=10)


def test_scrape_website_success(context_dev_toolkit):
    context_dev_toolkit.client.web.scrape.return_value = SimpleNamespace(
        url="https://example.com",
        metadata=SimpleNamespace(title="Example Domain"),
        markdown=SimpleNamespace(
            success=True,
            data="# Example Domain",
            error_code=None,
            message=None,
        ),
    )

    result = context_dev_toolkit.context_dev_scrape_website(
        "https://example.com"
    )

    assert result == {
        "url": "https://example.com",
        "title": "Example Domain",
        "markdown": "# Example Domain",
    }
    context_dev_toolkit.client.web.scrape.assert_called_once_with(
        url="https://example.com"
    )


def test_scrape_website_markdown_failure(context_dev_toolkit):
    context_dev_toolkit.client.web.scrape.return_value = SimpleNamespace(
        url="https://example.com",
        metadata=SimpleNamespace(title=None),
        markdown=SimpleNamespace(
            success=False,
            data=None,
            error_code="WEBSITE_BLOCKED",
            message="The website blocked the request.",
        ),
    )

    result = context_dev_toolkit.context_dev_scrape_website(
        "https://example.com"
    )

    assert result == {"error": "The website blocked the request."}


def test_scrape_website_exception(context_dev_toolkit):
    context_dev_toolkit.client.web.scrape.side_effect = Exception("API Error")

    result = context_dev_toolkit.context_dev_scrape_website(
        "https://example.com"
    )

    assert "error" in result
    assert "API Error" in result["error"]


def test_search_web_success(context_dev_toolkit):
    context_dev_toolkit.client.web.search.return_value = SimpleNamespace(
        results=[
            SimpleNamespace(
                title="CAMEL-AI",
                url="https://www.camel-ai.org",
                description="Finding the scaling laws of agents.",
                relevance="high",
            )
        ]
    )

    result = context_dev_toolkit.context_dev_search_web(
        "camel ai", num_results=3
    )

    assert result == {
        "results": [
            {
                "title": "CAMEL-AI",
                "url": "https://www.camel-ai.org",
                "description": "Finding the scaling laws of agents.",
            }
        ]
    }
    context_dev_toolkit.client.web.search.assert_called_once_with(
        query="camel ai", num_results=3
    )


def test_search_web_exception(context_dev_toolkit):
    context_dev_toolkit.client.web.search.side_effect = Exception("API Error")

    result = context_dev_toolkit.context_dev_search_web("camel ai")

    assert "error" in result
    assert "API Error" in result["error"]


def test_crawl_website_success(context_dev_toolkit):
    context_dev_toolkit.client.web.web_crawl_md.return_value = SimpleNamespace(
        results=[
            SimpleNamespace(
                markdown="# Home",
                metadata=SimpleNamespace(
                    url="https://example.com",
                    title="Home",
                    success=True,
                ),
            ),
            SimpleNamespace(
                markdown="",
                metadata=SimpleNamespace(
                    url="https://example.com/broken",
                    title="",
                    success=False,
                ),
            ),
        ]
    )

    result = context_dev_toolkit.context_dev_crawl_website(
        "https://example.com", max_pages=2
    )

    assert result == {
        "pages": [
            {
                "url": "https://example.com",
                "title": "Home",
                "markdown": "# Home",
            }
        ]
    }
    context_dev_toolkit.client.web.web_crawl_md.assert_called_once_with(
        url="https://example.com", max_pages=2
    )


def test_crawl_website_exception(context_dev_toolkit):
    context_dev_toolkit.client.web.web_crawl_md.side_effect = Exception(
        "API Error"
    )

    result = context_dev_toolkit.context_dev_crawl_website(
        "https://example.com"
    )

    assert "error" in result
    assert "API Error" in result["error"]


def test_map_website_success(context_dev_toolkit):
    context_dev_toolkit.client.web.map_urls.return_value = SimpleNamespace(
        domain="example.com",
        urls=[
            SimpleNamespace(url="https://example.com", title="Home"),
            SimpleNamespace(url="https://example.com/about", title=None),
        ],
    )

    result = context_dev_toolkit.context_dev_map_website(
        "example.com", max_links=10
    )

    assert result == {
        "domain": "example.com",
        "urls": ["https://example.com", "https://example.com/about"],
    }
    context_dev_toolkit.client.web.map_urls.assert_called_once_with(
        domain="example.com", max_links=10
    )


def test_map_website_exception(context_dev_toolkit):
    context_dev_toolkit.client.web.map_urls.side_effect = Exception(
        "API Error"
    )

    result = context_dev_toolkit.context_dev_map_website("example.com")

    assert "error" in result
    assert "API Error" in result["error"]


def test_get_tools_all_enabled(context_dev_toolkit):
    tool_names = [
        tool.get_function_name() for tool in context_dev_toolkit.get_tools()
    ]

    assert tool_names == [
        "context_dev_scrape_website",
        "context_dev_search_web",
        "context_dev_crawl_website",
        "context_dev_map_website",
    ]


def test_get_tools_respects_enable_flags():
    with patch("context.dev.ContextDev"):
        toolkit = ContextDevToolkit(
            api_key="test-key",
            enable_scrape=True,
            enable_search=True,
            enable_crawl=False,
            enable_map=False,
        )

    tool_names = [tool.get_function_name() for tool in toolkit.get_tools()]

    assert tool_names == [
        "context_dev_scrape_website",
        "context_dev_search_web",
    ]


def _scrape_response(markdown_text):
    return SimpleNamespace(
        url="https://example.com",
        metadata=SimpleNamespace(title="Example Domain"),
        markdown=SimpleNamespace(
            success=True,
            data=markdown_text,
            error_code=None,
            message=None,
        ),
    )


def test_scrape_website_truncates_long_markdown():
    with patch("context.dev.ContextDev"):
        toolkit = ContextDevToolkit(api_key="test-key", max_characters=10)
    toolkit.client.web.scrape.return_value = _scrape_response("a" * 25)

    result = toolkit.context_dev_scrape_website("https://example.com")

    assert result["markdown"] == "a" * 10 + "\n\n[Content truncated]"


def test_scrape_website_keeps_short_markdown():
    with patch("context.dev.ContextDev"):
        toolkit = ContextDevToolkit(api_key="test-key", max_characters=10)
    toolkit.client.web.scrape.return_value = _scrape_response("short")

    result = toolkit.context_dev_scrape_website("https://example.com")

    assert result["markdown"] == "short"


def test_scrape_website_no_limit_when_max_characters_is_none():
    with patch("context.dev.ContextDev"):
        toolkit = ContextDevToolkit(api_key="test-key", max_characters=None)
    toolkit.client.web.scrape.return_value = _scrape_response("a" * 50000)

    result = toolkit.context_dev_scrape_website("https://example.com")

    assert result["markdown"] == "a" * 50000


def test_crawl_website_truncates_each_page():
    with patch("context.dev.ContextDev"):
        toolkit = ContextDevToolkit(api_key="test-key", max_characters=5)
    toolkit.client.web.web_crawl_md.return_value = SimpleNamespace(
        results=[
            SimpleNamespace(
                markdown="0123456789",
                metadata=SimpleNamespace(
                    url="https://example.com", title="Home", success=True
                ),
            )
        ]
    )

    result = toolkit.context_dev_crawl_website("https://example.com")

    assert result["pages"][0]["markdown"] == "01234\n\n[Content truncated]"
