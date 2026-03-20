import unittest
from erpnext.support.ai.ticket_router import classify_and_route_ticket

class TestTicketRouter(unittest.TestCase):

    def test_happy_path_technical_support(self):
        subject = "Critical Error: Application Crash"
        body = "The system crashed unexpectedly during the save operation. Error code: 500."
        result = classify_and_route_ticket(subject, body)
        self.assertEqual(result["queue"], "Technical Support")
        self.assertIsNone(result["agent"])

    def test_happy_path_billing(self):
        subject = "Invoice Inquiry - Payment Overdue"
        body = "I received an invoice but I believe the payment has already been made. Please check our account."
        result = classify_and_route_ticket(subject, body)
        self.assertEqual(result["queue"], "Billing & Payments")
        self.assertIsNone(result["agent"])

    def test_happy_path_account_management(self):
        subject = "Cannot login to my account"
        body = "I have forgotten my password and need to reset it. My username is user@example.com."
        result = classify_and_route_ticket(subject, body)
        self.assertEqual(result["queue"], "Account Management")
        self.assertIsNone(result["agent"])
        
    def test_happy_path_sales_inquiry(self):
        subject = "Product Feature Request & Demo"
        body = "We are interested in learning more about your enterprise solution and would like to schedule a demo."
        result = classify_and_route_ticket(subject, body)
        self.assertEqual(result["queue"], "Sales Inquiry")
        self.assertIsNone(result["agent"])

    def test_edge_case_ambiguous_keywords(self):
        # Contains "issue" (Technical) and "invoice" (Billing)
        subject = "Issue with recent invoice"
        body = "I am facing an issue with the last invoice received. There might be a problem."
        result = classify_and_route_ticket(subject, body)
        # Based on the current logic, "issue" comes before "invoice" in the rules,
        # so it should route to Technical Support. This highlights a limitation.
        self.assertEqual(result["queue"], "Technical Support") 
        self.assertIsNone(result["agent"])

    def test_edge_case_mixed_keywords_priority(self):
        # Contains "error" (Technical) and "login" (Account Management)
        subject = "Login error"
        body = "I am getting an error when trying to access my account. The page is not loading."
        result = classify_and_route_ticket(subject, body)
        # "error" is in Technical Support, "login" is in Account Management.
        # The current logic picks the first match.
        self.assertEqual(result["queue"], "Technical Support")
        self.assertIsNone(result["agent"])

    def test_default_fallback(self):
        subject = "General Question"
        body = "I have a question about your services and how they can help my business. Can you provide more information?"
        result = classify_and_route_ticket(subject, body)
        self.assertEqual(result["queue"], "General Support")
        self.assertIsNone(result["agent"])

    def test_empty_input(self):
        subject = ""
        body = ""
        result = classify_and_route_ticket(subject, body)
        self.assertEqual(result["queue"], "General Support")
        self.assertIsNone(result["agent"])

if __name__ == '__main__':
    unittest.main()
