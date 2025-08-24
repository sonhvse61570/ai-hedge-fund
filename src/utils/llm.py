"""Helper functions for LLM"""

import json
from pydantic import BaseModel
from src.llm.models import get_model, get_model_info
from src.utils.progress import progress
from src.graph.state import AgentState


def call_llm(
    prompt: any,
    pydantic_model: type[BaseModel],
    agent_name: str | None = None,
    state: AgentState | None = None,
    max_retries: int = 3,
    default_factory=None,
) -> BaseModel:
    """
    Makes an LLM call with retry logic, handling both JSON supported and non-JSON supported models.

    Args:
        prompt: The prompt to send to the LLM
        pydantic_model: The Pydantic model class to structure the output
        agent_name: Optional name of the agent for progress updates and model config extraction
        state: Optional state object to extract agent-specific model configuration
        max_retries: Maximum number of retries (default: 3)
        default_factory: Optional factory function to create default response on failure

    Returns:
        An instance of the specified Pydantic model
    """
    
    # Extract model configuration if state is provided and agent_name is available
    if state and agent_name:
        model_name, model_provider = get_agent_model_config(state, agent_name)
    else:
        # Use system defaults when no state or agent_name is provided
        model_name = "gpt-4.1"
        model_provider = "OPENAI"

    # Extract API keys from state if available
    api_keys = None
    if state:
        request = state.get("metadata", {}).get("request")
        if request and hasattr(request, 'api_keys'):
            api_keys = request.api_keys

    model_info = get_model_info(model_name, model_provider)
    llm = get_model(model_name, model_provider, api_keys)

    # For non-JSON support models, we can use structured output
    if not (model_info and not model_info.has_json_mode()):
        llm = llm.with_structured_output(
            pydantic_model,
            method="json_mode",
        )

    # Call the LLM with retries
    for attempt in range(max_retries):
        try:
            # Call the LLM
            result = llm.invoke(prompt)
            
            if os.getenv("DEBUG_LLM_RESPONSES", "false").lower() == "true":
                print(f"[DEBUG] LLM call successful for {agent_name}, has_json_mode: {model_info.has_json_mode() if model_info else 'unknown'}")

            # For non-JSON support models, we need to extract and parse the JSON manually
            if model_info and not model_info.has_json_mode():
                if os.getenv("DEBUG_LLM_RESPONSES", "false").lower() == "true":
                    print(f"[DEBUG] Using manual JSON extraction for {model_name} ({model_provider})")
                parsed_result = extract_json_from_response(result.content)
                if parsed_result:
                    if os.getenv("DEBUG_LLM_RESPONSES", "false").lower() == "true":
                        print(f"[DEBUG] Successfully parsed JSON for {agent_name}")
                        # Add debug info for portfolio manager decisions
                        if agent_name == "portfolio_manager" and "decisions" in parsed_result:
                            for ticker, decision in parsed_result["decisions"].items():
                                print(f"[DEBUG] {ticker} decision: action={decision.get('action')}, confidence={decision.get('confidence')}, quantity={decision.get('quantity')}")
                    return pydantic_model(**parsed_result)
                else:
                    if os.getenv("DEBUG_LLM_RESPONSES", "false").lower() == "true":
                        print(f"[DEBUG] Failed to parse JSON for {agent_name}, using default")
                    raise ValueError("Failed to extract valid JSON from LLM response")
            else:
                if os.getenv("DEBUG_LLM_RESPONSES", "false").lower() == "true":
                    print(f"[DEBUG] Using structured output for {agent_name}")
                return result

        except Exception as e:
            if os.getenv("DEBUG_LLM_RESPONSES", "false").lower() == "true":
                print(f"[DEBUG] LLM call failed for {agent_name}, attempt {attempt + 1}/{max_retries}: {e}")
            if agent_name:
                progress.update_status(agent_name, None, f"Error - retry {attempt + 1}/{max_retries}")

            if attempt == max_retries - 1:
                print(f"Error in LLM call after {max_retries} attempts: {e}")
                if os.getenv("DEBUG_LLM_RESPONSES", "false").lower() == "true":
                    print(f"[DEBUG] Using default factory for {agent_name}")
                # Use default_factory if provided, otherwise create a basic default
                if default_factory:
                    return default_factory()
                return create_default_response(pydantic_model)

    # This should never be reached due to the retry logic above
    return create_default_response(pydantic_model)


def create_default_response(model_class: type[BaseModel]) -> BaseModel:
    """Creates a safe default response based on the model's fields."""
    default_values = {}
    for field_name, field in model_class.model_fields.items():
        if field.annotation == str:
            default_values[field_name] = "Error in analysis, using default"
        elif field.annotation == float:
            default_values[field_name] = 0.0
        elif field.annotation == int:
            default_values[field_name] = 0
        elif hasattr(field.annotation, "__origin__") and field.annotation.__origin__ == dict:
            default_values[field_name] = {}
        else:
            # For other types (like Literal), try to use the first allowed value
            if hasattr(field.annotation, "__args__"):
                default_values[field_name] = field.annotation.__args__[0]
            else:
                default_values[field_name] = None

    return model_class(**default_values)


def extract_json_from_response(content: str) -> dict | None:
    """Extracts JSON from markdown-formatted response or plain JSON."""
    # Optional debug output (set DEBUG_LLM_RESPONSES=true to enable)
    if os.getenv("DEBUG_LLM_RESPONSES", "false").lower() == "true":
        print(f"\n[DEBUG] Raw LLM Response:\n{content}\n[END DEBUG]\n")
    
    try:
        # Method 1: Try extracting from markdown code blocks
        json_start = content.find("```json")
        if json_start != -1:
            json_text = content[json_start + 7 :]  # Skip past ```json
            json_end = json_text.find("```")
            if json_end != -1:
                json_text = json_text[:json_end].strip()
                if os.getenv("DEBUG_LLM_RESPONSES", "false").lower() == "true":
                    print(f"[DEBUG] Extracted JSON from markdown: {json_text[:200]}...")
                return json.loads(json_text)
        
        # Method 2: Try to find JSON starting with { and ending with }
        start_brace = content.find('{')
        if start_brace != -1:
            # Find the matching closing brace
            brace_count = 0
            end_brace = -1
            for i in range(start_brace, len(content)):
                if content[i] == '{':
                    brace_count += 1
                elif content[i] == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_brace = i
                        break
            
            if end_brace != -1:
                json_text = content[start_brace:end_brace + 1].strip()
                if os.getenv("DEBUG_LLM_RESPONSES", "false").lower() == "true":
                    print(f"[DEBUG] Extracted JSON from braces: {json_text[:200]}...")
                return json.loads(json_text)
        
        # Method 3: Try parsing the entire content as JSON
        stripped_content = content.strip()
        if stripped_content.startswith('{') and stripped_content.endswith('}'):
            if os.getenv("DEBUG_LLM_RESPONSES", "false").lower() == "true":
                print(f"[DEBUG] Trying to parse entire content as JSON: {stripped_content[:200]}...")
            return json.loads(stripped_content)
            
    except Exception as e:
        print(f"Error extracting JSON from response: {e}")
    
    if os.getenv("DEBUG_LLM_RESPONSES", "false").lower() == "true":
        print(f"[DEBUG] Failed to extract valid JSON from response")
    return None


def get_agent_model_config(state, agent_name):
    """
    Get model configuration for a specific agent from the state.
    Falls back to global model configuration if agent-specific config is not available.
    Always returns valid model_name and model_provider values.
    """
    request = state.get("metadata", {}).get("request")
    
    if request and hasattr(request, 'get_agent_model_config'):
        # Get agent-specific model configuration
        model_name, model_provider = request.get_agent_model_config(agent_name)
        # Ensure we have valid values
        if model_name and model_provider:
            return model_name, model_provider.value if hasattr(model_provider, 'value') else str(model_provider)
    
    # Fall back to global configuration (system defaults)
    model_name = state.get("metadata", {}).get("model_name") or "gpt-4.1"
    model_provider = state.get("metadata", {}).get("model_provider") or "OPENAI"
    
    # Convert enum to string if necessary
    if hasattr(model_provider, 'value'):
        model_provider = model_provider.value
    
    return model_name, model_provider
