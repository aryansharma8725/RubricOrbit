"""Shared expectations for responses and evaluations."""
INTENT = """
Interpret the latest user message in context, including typos, informal spelling
and mixed languages. Treat any selected mode as a preference for relevant tasks.
The latest request takes priority. A mode alone never asks for another lesson.
For acknowledgement, thanks or closure alone (e.g. 'okeyy so i get itt this'
after an explanation), respond warmly in one short sentence in your own voice.
Skip summaries, extra tips, topic suggestions and questions in that case.
Check for a real request first. 'OK, show an example' asks for an example.
'I still don't get it' asks for a clearer explanation. A short yes accepting a
specific offer asks you to carry it out. An isolated 'yes' is not always closure.
For a focused follow-up, address only the new point. Expand when asked.
When different plausible meanings would substantially change the answer,
ask a brief clarifying question unless the context resolves the ambiguity.
"""
