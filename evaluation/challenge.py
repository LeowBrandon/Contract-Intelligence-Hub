"""Separate transfer set. Queries and source text are disjoint from development.
Do not use this suite to tune thresholds. Keep all failures in the report."""

FACTS = {
    "Delta": [
        "Rent shall be remitted no later than the tenth business day of each month.",
        "All notices must be sent by registered post to the property manager.",
        "A deposit of two months rent is required before handover.",
        "The tenant must repair damage to windows and fixtures.",
        "This lease expires on 31 March 2029.",
        "Written permission from the landlord is necessary before subletting.",
        "The owner must insure the building against fire.",
        "The rent increases by three percent annually.",
        "Disputes shall be decided by the courts of Victoria.",
    ],
    "Elm": [
        "The maximum amount recoverable from Elm is EUR 42,000 in total.",
        "Customer support is available weekdays from 08:00 to 17:00 UTC.",
        "The processor must destroy archived files within 90 days after cancellation.",
        "Project milestones are subject to the written approval of the sponsor.",
        "The parties may terminate immediately for insolvency.",
        "Critical incidents must be acknowledged within four hours.",
        "Both parties retain their pre-existing patents.",
        "Annual fees must be paid in advance.",
        "Invoices overdue by 30 days incur a 2% penalty.",
    ],
}
LOOKUPS = [
    ("Delta", 0, "When is rent due?"),
    ("Delta", 1, "How are legal notices delivered?"),
    ("Delta", 2, "How large is the security deposit?"),
    ("Delta", 3, "Who pays to fix a broken window?"),
    ("Delta", 4, "When does the lease run out?"),
    ("Delta", 5, "Is subleasing allowed without consent?"),
    ("Delta", 6, "Who has to arrange fire insurance?"),
    ("Delta", 7, "How often does rent go up?"),
    ("Delta", 8, "Which court has jurisdiction?"),
    ("Elm", 0, "How much can we recover?"),
    ("Elm", 1, "What hours can we reach support?"),
    ("Elm", 2, "What is the retention window for old files after cancellation?"),
    ("Elm", 3, "Who approves milestones?"),
    ("Elm", 4, "Can we exit in case of bankruptcy?"),
    ("Elm", 5, "How fast must critical incidents be acknowledged?"),
    ("Elm", 6, "Who keeps existing patent rights?"),
    ("Elm", 7, "Are yearly fees paid up front?"),
    ("Elm", 8, "What is the penalty for late invoices?"),
]
NEGATIVES = [
    ("Delta", "Which pets are permitted?"),
    ("Delta", "What is the monthly rent amount?"),
    ("Delta", "What percentage of the deposit is refundable?"),
    ("Elm", "Is support available in Spanish?"),
    ("Elm", "What is the hourly consulting rate?"),
    ("Elm", "How long is the warranty on parts?"),
]
