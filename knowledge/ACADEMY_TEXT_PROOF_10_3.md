# Academy 10.3 — controlled text-to-proof bridge

Parse the three explicitly supported synthetic premise grammars and scoped
questions, preserving exact text offsets. Reconstruct facts from the
rendered text alone, not the generator's hidden facts/query fields.
Apply the 10.2 proof rules and return source spans, plus a replayable
receipt for entailed or not-entailed results. Not entailed does not
mean false in the world. Reject unsupported wording rather than guessing.
Eight fixed robustness cases exercise negation, conditional wording,
quotation, trailing uncertainty, incomplete and unscoped text, and
hierarchy direction. This is a narrow controlled-language parser, not
learned extraction or a general Norwegian parser.

Replay one 10.2 neural training arm. Pass its actual predictions through
the proof gate, abstaining on disagreement, unsupported text or neural
abstention. Report neural accuracy, rule-only accuracy and hybrid coverage
separately. Agreement is not independent evidence of learned reasoning:
the parser uses known task templates, and the test is a repeated synthetic
diagnostic. Never infer real-world truth from the scoped proof, update the
canonical graph, or train on authentic material. No deployment.
