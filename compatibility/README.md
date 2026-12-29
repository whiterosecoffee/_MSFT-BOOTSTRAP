# Compatibility Testing

| Experiment | Control | Evidence |
|---|---|---|
| [Twin 01](twin-01/README.md) | [A12 chat frontend](../bootstrap/originals/azure-openai-chat-frontend) | [27 matching checkpoints](twin-01/results.json) including two recorded responses and a 12-turn sequence. A deliberate history change was detected. |
| [Skill and workflow checks](skills-lab/README.md) | [Microsoft Reference](../reference/README.md) | [SDK checks](skills-lab/results.json) for the earlier revision-matching experiment. This separate exercise uses Python Agent Framework. |
| [Microsoft application twin](microsoft-twin/README.md) | A12 and selected [A04 Python handlers](../bootstrap/originals/azure-search-openai-demo/app/backend) | [Mapping and reconstruction](microsoft-twin/audit.json), [browser exchange](microsoft-twin/results.json) and [model feedback](microsoft-twin/exchange.json). |

Twin 01 works independently of agent SDKs and uses local replies. The skills lab exercises a typed workflow. The Microsoft application twin reuses the client and reports its findings through that workflow. The [architecture map](microsoft-twin/feature-design.md) identifies what to replace and what to retest.
