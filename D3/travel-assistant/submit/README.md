# Travel Assistant API - LangGraph + Gemini

## Overview
An intelligent travel assistant built with LangGraph and Google Gemini that provides flight recommendations, weather forecasts, and tourist attractions.

## Design Decisions

### Architecture
- **LangGraph**: Stateful workflow orchestration with conditional routing
- **Gemini API**: LLM for natural language generation
- **FastAPI**: High-performance REST API framework

### Implementation Details
1. **Tool Routing**: Keyword-based routing determines which tools to call
2. **State Management**: LangGraph TypedDict tracks user prompt, tool outputs, and final response
3. **Retry Logic**: Exponential backoff (1s, 2s, 4s) handles transient API failures
4. **Streaming**: Gemini streaming enabled for better UX (collected into full response)

### Tool Design
All tools return structured dictionaries with mock data for assignment purposes.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
