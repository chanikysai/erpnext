from .ai.ticket_router import classify_and_route_ticket

# TODO: Add a new field 'assigned_queue' (Data or Select type) to the Issue doctype
# to store the automatically assigned queue.

	def on_update(self):
		# Add a communication in the issue timeline
		if self.flags.create_communication and self.via_customer_portal:
			self.create_communication()
			self.flags.communication_created = None

		# --- Feature 2.4: AI-Driven Customer Support Ticket Routing ---
		# Automatically classify and route the ticket if it's a new ticket
		# or if subject/description has changed.
		# This logic assumes that 'assigned_queue' field exists on the Issue doctype.
		# For now, we will print the classification result.
		routing_result = classify_and_route_ticket(self.subject, self.description)
		print(f"Ticket Routing Suggestion for Issue #{self.name}: Queue='{routing_result['queue']}', Agent='{routing_result['agent']}'")
		
		# If the 'assigned_queue' field existed, we would set it like this:
		# self.assigned_queue = routing_result["queue"]
		# --- End Feature 2.4 ---
