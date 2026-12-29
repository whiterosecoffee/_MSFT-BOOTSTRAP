# Compatibility Testing

| Experiment | Control | Evidence |
|---|---|---|
| [Twin 01](twin-01/README.md) | [A12 chat frontend](../bootstrap/originals/azure-openai-chat-frontend) | [27 matching checkpoints](twin-01/results.json) including two recorded responses and a 12-turn sequence. A deliberate history change was detected. |
| [Skill and workflow checks](skills-lab/README.md) | [Microsoft Reference](../reference/README.md) | [SDK checks](skills-lab/results.json) for the earlier revision-matching experiment. This separate exercise uses Python Agent Framework. |

The first experiment works independently of the agent SDKs. It serves both clients on loopback and never calls Azure. The second explores how SDKs and other tools consume the same source material. The findings measure different things.
