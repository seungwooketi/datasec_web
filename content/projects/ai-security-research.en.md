---
short: AI Security Research
consortium_lead: KETI (AI Data and Security Research Center)
---

AI Security Research (Korean title: Self-Evolving AI Security Response Technology) looks at how industrial knowledge such as process recipes, drawings, equipment data and operating know-how can leak when AI is put to work in industry, and builds a protection technology for each path. It is an in-house basic research project of the Korea Electronics Technology Institute (KETI), runs from August 2026 to June 2031, and is led by the AI Data and Security Research Center.

With AI, what needs protecting has grown from systems and networks to models, training data, search indexes and the permissions handed to agents. Industrial knowledge leaves not through vulnerabilities or malware but through permitted channels: ordinary queries, input to external AI services, and tool calls. Firewalls, access control and file-level export control are not enough on their own. The project treats three leak paths.

- **Model path**: a manufacturing AI model offered to partners or customers over an API is copied through repeated queries
- **Data path**: in-house document search (RAG) and generative AI at work let document fragments and generated output slip outside existing controls
- **Agent path**: an agent connected to business systems sends data out because of a tampered tool or a hidden instruction

![Diagram placing MESH, SCOPE, ASPEC and TRACE at the policy enforcement points between the external, service, business and manufacturing zones](/assets/news/2026-12-ai-security-research/zero-trust-architecture-en.png "The Zero Trust structure and where the four technologies sit")

# Key capabilities

- **MESH, detecting and blocking model theft**: noticing queries that try to copy a model, adjusting responses, and tracing where a copied model came from
- **SCOPE, data classification and policy gateway**: assigning a security grade to data with its reasons, and controlling export at the level of the fragments and outputs AI handles
- **ASPEC, agent permission specification and conformance checking**: specifying what an agent is allowed to do, and blocking tool calls that differ from the specification before they run
- **TRACE, agent execution tracing and export control**: tracing an agent's execution step by step, and requiring human confirmation at risky steps

# Plan

The work runs in two phases. Phase 1 develops MESH and SCOPE for the model and data paths; phase 2 develops ASPEC and TRACE for the agent path. "Self-evolving" in the Korean title refers to keeping evaluation and defence updated as fast as attacks change. Results will be shared through papers and patents, and through open international standards work on AI bills of materials and agent security.
