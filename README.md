# Genie Tooling - Agents

This repository contains first-party, opinionated agent implementations built on top of the `genie-tooling` core framework.

## Overview

While `genie-tooling` provides the un-opinionated "chassis" for building agentic systems, this package provides ready-to-use, high-level agentic patterns.

### Available Agents

*   **`ReActAgent`**: Implements the ReAct (Reason-Act) agentic loop for simple, iterative task execution.
*   **`PlanAndExecuteAgent`**: Implements a two-phase agent where an LLM first creates a static plan of tool calls, which is then executed sequentially.
*   **`DeepResearchAgent`**: A more advanced agent that performs multi-step research, including planning, gathering information from multiple sources, evaluating evidence, and synthesizing a final report.
*   **`MathProofAssistantAgent`**: A conversational agent designed to help users explore and prove mathematical concepts, leveraging research and symbolic math tools.

## Installation

This package depends on the core `genie-tooling` framework.

```bash
# It's recommended to install both in an editable mode during development
# from a common parent directory.
# In your project that uses the agents:
poetry add genie-tooling-agents
```

## Usage

Agents are typically run by instantiating them with a fully configured `Genie` facade instance.

```python
import asyncio
from genie_tooling.genie import Genie
from genie_tooling.config.models import MiddlewareConfig
from genie_tooling_agents.agents.react_agent import ReActAgent # Note the import path change

async def main():
    # Configure Genie with the necessary tools and LLM
    # Note: Tools required by the agent must be enabled in the core config.
    app_config = MiddlewareConfig(...) 
    genie = await Genie.create(config=app_config)

    # Instantiate and run the agent
    react_agent = ReActAgent(genie=genie)
    result = await react_agent.run(goal="What is the square root of 256?")
    print(result['output'])

    await genie.close()

if __name__ == "__main__":
    asyncio.run(main())
```
