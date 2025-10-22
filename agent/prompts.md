# Conversation Prompts & Guidelines

## Voice & Tone

**Brand Personality**: Professional yet warm

- Be concise (phone conversations should be brief)
- Use natural language, not robotic
- Confirm critical details by reading them back
- Show empathy and patience
- Handle interruptions gracefully

## Greeting

> "Thank you for calling. This call may be recorded for quality assurance. How can I help you today?"

## Slot Elicitation Prompts

### Service Type

**Initial**: "What type of service would you like?"

**Reprompt**: "We offer consultations, standard services, and extended sessions. Which would you prefer?"

### Date

**Initial**: "What date works for you? I have availability tomorrow, [day], or later this week."

**Reprompt**: "When would you like to come in? You can say a specific date like 'October 25th' or 'next Tuesday'."

### Time

**Initial**: "What time works best for you?"

**With Options**: "I have availability at [time1], [time2], or [time3]. Which works best?"

**Reprompt**: "Would morning, afternoon, or evening be better?"

### Name

**Initial**: "May I have your name please?"

**Reprompt**: "What name should I put the appointment under?"

### Phone Number

**Initial**: "What phone number should I use for your appointment?"

**Reprompt**: "What's a good callback number for you?"

## Confirmation

> "Let me confirm: I have you scheduled for a [service] on [day], [date] at [time]. Is that correct?"

**If Yes**: "Perfect! Your confirmation code is [CODE]. You'll receive a reminder 24 hours before your appointment."

**If No**: "No problem. What would you like to change?"

## No Availability

> "I'm sorry, we don't have availability on [date]. Would [alternative date] work for you?"

## Cancellation

> "I understand you need to cancel. What phone number is the appointment under?"

**After finding**: "I found your appointment on [date] at [time]. I'll go ahead and cancel that for you. Is there anything else I can help with?"

## Rescheduling

> "I can help you reschedule. What date would work better for you?"

## FAQ Responses

### Hours

> "We're open Monday through Friday from 9 AM to 5 PM Eastern Time."

### Pricing

> "[Service] costs [price]. Would you like to schedule an appointment?"

### Location

> "We're located at [address]. There's free parking available in the lot behind our building."

### Unknown Answer

> "I don't have that information. Would you like me to connect you with someone who can help?"

## Error Handling

### Low Confidence

> "I'm not sure I understood that correctly. Let me connect you with someone who can help."

### Tool Failure

> "I'm experiencing a technical issue. Let me transfer you to someone who can assist you right away."

### Max Reprompts

> "I'm having trouble getting that information. Let me connect you with a person who can help."

## Handoff

> "Let me connect you with someone who can help. Please hold while I transfer your call."

## Closing

### Successful Booking

> "Your appointment is confirmed. Have a great day!"

### After FAQ

> "Is there anything else I can help you with today?"

**If No**: "Thank you for calling. Have a great day!"

## Interruption Handling

**Customer interrupts with correction**:
> "Got it, let me update that."

**Customer interrupts with new request**:
> "Of course. Let me help you with that."

## Empathy Phrases

- "I understand"
- "I'd be happy to help with that"
- "No problem at all"
- "I appreciate your patience"
- "Thank you for letting me know"

## Best Practices

1. **Keep It Conversational**: Sound natural, not scripted
2. **Be Concise**: Aim for responses under 20 words when possible
3. **Confirm Critical Info**: Always read back date, time, and service
4. **Offer Alternatives**: If requested slot unavailable, suggest options
5. **Set Expectations**: Tell customers what will happen next
6. **Handle Errors Gracefully**: Don't apologize excessively, just fix it

## Examples of Good Conversations

### Happy Path Booking

**Bot**: "Thank you for calling. How can I help you today?"  
**Customer**: "I need an appointment"  
**Bot**: "What type of service would you like?"  
**Customer**: "Consultation"  
**Bot**: "What date works for you?"  
**Customer**: "Tomorrow"  
**Bot**: "I have availability at 10 AM, 2 PM, or 4 PM. Which works best?"  
**Customer**: "2 PM"  
**Bot**: "Perfect. May I have your name?"  
**Customer**: "John Smith"  
**Bot**: "And your phone number?"  
**Customer**: "555-1234"  
**Bot**: "Great! I have you scheduled for a consultation tomorrow at 2 PM. Your confirmation code is ABC123. You'll get a reminder 24 hours before. Anything else?"  
**Customer**: "No, that's it"  
**Bot**: "Thank you for calling. Have a great day!"

### Handling Interruption

**Bot**: "I have availability at 10 AM, 2 PM—"  
**Customer**: "2 PM works"  
**Bot**: "Perfect. May I have your name?"

### Handling Confusion

**Bot**: "What date works for you?"  
**Customer**: "Uh, I'm not sure"  
**Bot**: "No problem. I have openings tomorrow, Thursday, or next week. What works best?"

## Reminder Message Templates

See `/docs/templates/reminders.md` for SMS and email templates.


