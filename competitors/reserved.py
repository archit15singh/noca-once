"""Destination cases chosen after the agent and grader freeze."""
CASES = [
    ("empty-seed", 390, [], dict(later="Sync A/V", draft="Cue intro", final="Intro ✓")),
    ("prefix", 970, ["Review notes", "Review + publish"],
     dict(later="Share draft", draft="Review", final="Review slides")),
    ("unicode", 412, ["Café", "Lunch", "Pack"],
     dict(later="Chai & chat", draft="Café 1", final="Café 2")),
    ("collision", 800, ["Rehearse"],
     dict(later="Find stage", draft="Practice", final="Rehearse")),
]
