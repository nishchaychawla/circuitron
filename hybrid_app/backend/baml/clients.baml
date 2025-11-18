// Client definitions taken from the official BAML docs:
// https://docs.boundaryml.com/docs/snippets/clients/overview

client<llm> OpenAIPlanner {
  provider openai-responses
  options {
    model "gpt-4o-mini"
    api_key env.OPENAI_API_KEY
  }
}

client<llm> OpenAIRuntime {
  provider openai-responses
  retry_policy Exponential
  options {
    model "gpt-4o-mini"
    api_key env.OPENAI_API_KEY
  }
}

retry_policy Exponential {
  max_retries 2
  strategy {
    type exponential_backoff
    delay_ms 300
    multiplier 1.5
    max_delay_ms 5000
  }
}
