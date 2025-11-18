import "clients.baml"

// Schema describing each agent output we expect to receive in Python.
class FileDelta {
  path string
  contents string
}

class PluginDelta {
  event_type string
  payload string
}

class PlannerIntent {
  project_id string
  prompt string
  latest_files map<string, string>
  recent_plugin_events PluginDelta[]
  last_agent_message string?
}

class PlannerStep {
  stage "planning" | "validation" | "runtime" | "erc"
  message string
  files FileDelta[]
}

function AgenticPCBPlanner(intent: PlannerIntent) -> PlannerStep {
  client OpenAIPlanner
  prompt #"
    You are an assistant coordinating a multi-agent Circuitron-style flow.
    Project: {{ intent.project_id }}

    User request:
    {{ intent.prompt }}

    Previous response:
    {{ intent.last_agent_message or "(none)" }}

    Recent KiCad plugin events:
    {% for event in intent.recent_plugin_events %}
    - {{ event.event_type }} => {{ event.payload }}
    {% endfor %}

    Latest files:
    {% for path, contents in intent.latest_files %}
    --- {{ path }} ---
    {{ contents[:4000] }}
    {% endfor %}

    Produce the next best step. Always fill {{ ctx.output_format }}
  "#
}
