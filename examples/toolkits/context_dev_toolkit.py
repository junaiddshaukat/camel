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
from camel.agents import ChatAgent
from camel.models import ModelFactory
from camel.toolkits import ContextDevToolkit
from camel.types import ModelPlatformType, ModelType


def main():
    # Requires CONTEXT_DEV_API_KEY in the environment, plus the API key for
    # the model platform below.
    context_dev_toolkit = ContextDevToolkit()

    model = ModelFactory.create(
        model_platform=ModelPlatformType.DEFAULT,
        model_type=ModelType.DEFAULT,
    )

    agent = ChatAgent(
        system_message="You are a research assistant. Use the "
        "ContextDevToolkit to search the web and read pages before you "
        "answer. Cite the URL you used.",
        model=model,
        tools=context_dev_toolkit.get_tools(),
    )

    # Search the web, scrape one result, then answer from it.
    response = agent.step(
        "Search the web for the CAMEL-AI multi-agent framework, scrape the "
        "most relevant result, and tell me in two sentences what it is."
    )
    for tool_call in response.info['tool_calls']:
        print(tool_call.tool_name, tool_call.args)
    print(response.msgs[0].content)
    '''
    ===============================================================================
    context_dev_search_web {'query': 'CAMEL-AI multi-agent framework',
    'num_results': 3}
    context_dev_scrape_website {'url': 'https://github.com/camel-ai/camel'}
    CAMEL-AI is the first and the best open-source multi-agent framework
    designed to study and find the scaling laws of agents by simulating
    large-scale multi-agent systems that can evolve through data generation
    and interactions with environments. It supports features like stateful
    memory, dynamic communication, and scalability to millions of agents, and
    is used for diverse research and practical applications in multi-agent
    systems.

    Source: https://github.com/camel-ai/camel
    ===============================================================================
    '''


if __name__ == "__main__":
    main()
