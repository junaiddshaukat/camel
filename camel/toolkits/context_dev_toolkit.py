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
import os
from typing import Any, Dict, List, Optional

from camel.toolkits.base import BaseToolkit
from camel.toolkits.function_tool import FunctionTool
from camel.utils import MCPServer, api_keys_required

_TRUNCATION_NOTICE = "\n\n[Content truncated]"


@MCPServer()
class ContextDevToolkit(BaseToolkit):
    r"""A toolkit for scraping, searching, crawling and mapping the web with
    the `Context.dev <https://context.dev>`_ API.

    Pages are returned as clean Markdown, so agents can read them directly.

    Notes:
        To use this toolkit, set the ``CONTEXT_DEV_API_KEY`` environment
        variable or pass ``api_key`` to the constructor. A key is available
        from the Context.dev dashboard.

    References:
        https://docs.context.dev
    """

    @api_keys_required(
        [
            ("api_key", "CONTEXT_DEV_API_KEY"),
        ]
    )
    def __init__(
        self,
        api_key: Optional[str] = None,
        timeout: Optional[float] = None,
        enable_scrape: bool = True,
        enable_search: bool = True,
        enable_crawl: bool = True,
        enable_map: bool = True,
        max_characters: Optional[int] = 20000,
    ) -> None:
        r"""Initializes the ContextDevToolkit.

        Args:
            api_key (Optional[str]): The Context.dev API key. If not provided,
                it is read from the ``CONTEXT_DEV_API_KEY`` environment
                variable. (default: :obj:`None`)
            timeout (Optional[float]): The timeout for API requests, in
                seconds. (default: :obj:`None`)
            enable_scrape (bool): Whether to expose the scrape tool.
                (default: :obj:`True`)
            enable_search (bool): Whether to expose the search tool.
                (default: :obj:`True`)
            enable_crawl (bool): Whether to expose the crawl tool.
                (default: :obj:`True`)
            enable_map (bool): Whether to expose the map tool.
                (default: :obj:`True`)
            max_characters (Optional[int]): The maximum number of Markdown
                characters returned per page by the scrape and crawl tools.
                Longer pages are cut and end with a truncation notice. Set to
                :obj:`None` to return full pages. (default: :obj:`20000`)
        """
        super().__init__(timeout=timeout)
        try:
            from context.dev import ContextDev
        except ImportError:
            raise ImportError(
                "Please install the context.dev package first. "
                "You can install it by running `pip install context.dev`."
            )

        client_kwargs: Dict[str, Any] = {
            "api_key": api_key or os.environ.get("CONTEXT_DEV_API_KEY"),
        }
        if timeout is not None:
            client_kwargs["timeout"] = timeout
        self.client = ContextDev(**client_kwargs)

        self.enable_scrape = enable_scrape
        self.enable_search = enable_search
        self.enable_crawl = enable_crawl
        self.enable_map = enable_map
        self.max_characters = max_characters

    def _truncate(self, markdown: str) -> str:
        r"""Cuts Markdown to ``max_characters`` and marks it as truncated."""
        if self.max_characters is None or len(markdown) <= self.max_characters:
            return markdown
        return markdown[: self.max_characters] + _TRUNCATION_NOTICE

    def context_dev_scrape_website(self, url: str) -> Dict[str, Any]:
        r"""Scrapes a single web page and returns its content as Markdown.

        Args:
            url (str): The full URL of the page to scrape, including
                ``http://`` or ``https://``.

        Returns:
            Dict[str, Any]: A dictionary with the page ``url``, ``title`` and
                ``markdown`` content, or a dictionary with an ``error`` key if
                the scrape failed.
        """
        try:
            response = self.client.web.scrape(url=url)
            markdown = response.markdown
            if markdown.success is False or markdown.data is None:
                return {
                    "error": markdown.message
                    or f"Failed to scrape {url}: {markdown.error_code}"
                }
            return {
                "url": response.url,
                "title": response.metadata.title,
                "markdown": self._truncate(markdown.data),
            }
        except Exception as e:
            return {"error": f"Failed to scrape {url}: {e!s}"}

    def context_dev_search_web(
        self, query: str, num_results: int = 5
    ) -> Dict[str, Any]:
        r"""Searches the web and returns the top results.

        Args:
            query (str): The search query. Supports operators such as
                ``site:``, ``intitle:`` and quoted phrases.
            num_results (int): The number of results to return.
                (default: :obj:`5`)

        Returns:
            Dict[str, Any]: A dictionary with a ``results`` list, where each
                result has a ``title``, ``url`` and ``description``, or a
                dictionary with an ``error`` key if the search failed.
        """
        try:
            response = self.client.web.search(
                query=query, num_results=num_results
            )
            return {
                "results": [
                    {
                        "title": result.title,
                        "url": result.url,
                        "description": result.description,
                    }
                    for result in response.results
                ]
            }
        except Exception as e:
            return {"error": f"Failed to search for '{query}': {e!s}"}

    def context_dev_crawl_website(
        self, url: str, max_pages: int = 5
    ) -> Dict[str, Any]:
        r"""Crawls a website from a start URL and returns each page as
        Markdown.

        Args:
            url (str): The start URL, including ``http://`` or ``https://``.
            max_pages (int): The maximum number of pages to crawl.
                (default: :obj:`5`)

        Returns:
            Dict[str, Any]: A dictionary with a ``pages`` list, where each page
                has a ``url``, ``title`` and ``markdown``, or a dictionary with
                an ``error`` key if the crawl failed. Pages that could not be
                fetched are left out.
        """
        try:
            response = self.client.web.web_crawl_md(
                url=url, max_pages=max_pages
            )
            return {
                "pages": [
                    {
                        "url": page.metadata.url,
                        "title": page.metadata.title,
                        "markdown": self._truncate(page.markdown),
                    }
                    for page in response.results
                    if page.metadata.success
                ]
            }
        except Exception as e:
            return {"error": f"Failed to crawl {url}: {e!s}"}

    def context_dev_map_website(
        self, domain: str, max_links: int = 100
    ) -> Dict[str, Any]:
        r"""Lists the URLs found on a website, without their content.

        Args:
            domain (str): The domain to map, such as ``docs.camel-ai.org``.
            max_links (int): The maximum number of URLs to return.
                (default: :obj:`100`)

        Returns:
            Dict[str, Any]: A dictionary with the mapped ``domain`` and a
                ``urls`` list of URL strings, or a dictionary with an
                ``error`` key if mapping failed.
        """
        try:
            response = self.client.web.map_urls(
                domain=domain, max_links=max_links
            )
            return {
                "domain": response.domain,
                "urls": [item.url for item in response.urls],
            }
        except Exception as e:
            return {"error": f"Failed to map {domain}: {e!s}"}

    def get_tools(self) -> List[FunctionTool]:
        r"""Returns a list of FunctionTool objects representing the enabled
        functions in the toolkit.

        Returns:
            List[FunctionTool]: A list of FunctionTool objects representing
                the enabled functions in the toolkit.
        """
        tools: List[FunctionTool] = []
        if self.enable_scrape:
            tools.append(FunctionTool(self.context_dev_scrape_website))
        if self.enable_search:
            tools.append(FunctionTool(self.context_dev_search_web))
        if self.enable_crawl:
            tools.append(FunctionTool(self.context_dev_crawl_website))
        if self.enable_map:
            tools.append(FunctionTool(self.context_dev_map_website))
        return tools
