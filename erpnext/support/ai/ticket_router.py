import json

def classify_and_route_ticket(subject: str, body: str) -> dict:
    """
    Classifies and routes a support ticket based on its subject and body.
    This is a simple keyword-based classifier.
    """
    subject = subject.lower()
    body = body.lower()
    
    routing_rules = {
        "Technical Support": ["error", "bug", "issue", "failure", "crash", "buggy", "not working", "broken"],
        "Billing & Payments": ["invoice", "payment", "charge", "billing", "refund", "credit", "subscription", "fee"],
        "Account Management": ["login", "password", "account", "profile", "signup", "access", "user", "credentials"],
        "Sales Inquiry": ["product", "feature", "demo", "quote", "pricing", "buy", "purchase", "inquiry"]
    }
    
    # Simple keyword matching
    for queue, keywords in routing_rules.items():
        for keyword in keywords:
            if keyword in subject or keyword in body:
                # For simplicity, assign to the first matching queue.
                # A more advanced system would score and pick the best match.
                # For now, we'll return a simple structure.
                # We can also try to map to specific agents if needed, but that's complex for now.
                return {"queue": queue, "agent": None} # Agent assignment is out of scope for this basic version
                
    # Default fallback if no keywords match
    return {"queue": "General Support", "agent": None}

if __name__ == '__main__':
    # Example Usage:
    ticket1_subject = "Website is down"
    ticket1_body = "I am getting an error when trying to access the main page. It says 'Server Error'."
    print(f"Ticket 1: Subject='{ticket1_subject}', Body='{ticket1_body}'")
    print(f"Routing: {classify_and_route_ticket(ticket1_subject, ticket1_body)}
")

    ticket2_subject = "Question about pricing"
    ticket2_body = "Can you please provide a quote for your enterprise plan? We are interested in purchasing."
    print(f"Ticket 2: Subject='{ticket2_subject}', Body='{ticket2_body}'")
    print(f"Routing: {classify_and_route_ticket(ticket2_subject, ticket2_body)}
")

    ticket3_subject = "Forgot my password"
    ticket3_body = "I can't log in because I forgot my password. How can I reset it?"
    print(f"Ticket 3: Subject='{ticket3_subject}', Body='{ticket3_body}'")
    print(f"Routing: {classify_and_route_ticket(ticket3_subject, ticket3_body)}
")

    ticket4_subject = "General Inquiry"
    ticket4_body = "I have a general question about your services."
    print(f"Ticket 4: Subject='{ticket4_subject}', Body='{ticket4_body}'")
    print(f"Routing: {classify_and_route_ticket(ticket4_subject, ticket4_body)}
")
