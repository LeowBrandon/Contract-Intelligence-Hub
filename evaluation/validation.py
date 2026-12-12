"""Additional fixed synthetic cases, separate from the development and challenge sets."""

FACTS = {
    "Harbor": [
        "The carrier must deliver the goods to Port Klang by 16 September 2028.",
        "Title passes to the buyer when the full price has been received.",
        "Invoices must be settled within 20 calendar days.",
        "The consignee shall inspect shipments immediately upon arrival.",
        "Storage fees are MYR 180 per pallet per week.",
        "The supplier is liable for transit losses up to USD 70,000.",
        "Both parties may terminate on 14 days written notice.",
        "The vendor shall retain customs forms for seven years.",
        "The contract is governed by the laws of Thailand.",
    ],
    "Juniper": [
        "Monthly hosting costs USD 980 excluding tax.",
        "No advance payment is required for the first month.",
        "The service provider must restore lost data within six hours.",
        "Midnight maintenance windows are excluded from downtime calculations.",
        "The platform must achieve an uptime of 99.8% measured monthly.",
        "Each customer is responsible for rotating its access keys.",
        "Source code remains the exclusive property of the developer.",
        "The subscription shall renew for a further year only upon signed confirmation.",
        "The supplier must provide an independent audit report each January.",
    ],
}
LOOKUPS = [
    ("Harbor", 0, "Where is delivery to be made?"),
    ("Harbor", 1, "When does ownership transfer to the buyer?"),
    ("Harbor", 2, "How many days are allowed for invoice settlement?"),
    ("Harbor", 3, "Who has to examine shipments?"),
    ("Harbor", 4, "What is the weekly storage fee?"),
    ("Harbor", 5, "Is liability for transit losses limited?"),
    ("Harbor", 6, "How much notice does termination require?"),
    ("Harbor", 7, "How long should customs documents be kept?"),
    ("Harbor", 8, "What is the governing law?"),
    ("Juniper", 0, "What is the monthly hosting amount?"),
    ("Juniper", 1, "Is prepayment mandatory for month one?"),
    ("Juniper", 2, "How quickly must missing data be recovered?"),
    ("Juniper", 3, "Does maintenance count as downtime?"),
    ("Juniper", 4, "What percentage uptime is guaranteed?"),
    ("Juniper", 5, "Whose duty is it to rotate keys?"),
    ("Juniper", 6, "Who retains ownership of the code?"),
    ("Juniper", 7, "Is renewal subject to a signature?"),
    ("Juniper", 8, "When do we receive the audit report?"),
]
NEGATIVES = [
    ("Harbor", "Are customs duties refundable?"),
    ("Harbor", "How many pallets are shipped?"),
    ("Harbor", "What are the penalties for damaged goods?"),
    ("Juniper", "Where is the data center?"),
    ("Juniper", "What is the tax rate?"),
    ("Juniper", "What is the minimum number of users?"),
]
