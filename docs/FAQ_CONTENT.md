# FAQ Content (Knowledge Base)

## Overview

This document contains placeholder FAQ content for the AI assistant. Content is loaded into S3 and retrieved via RAG when customers ask questions.

**Important**: Update this content with your actual business information before deployment.

---

## Business Hours

### Question: What are your hours?

**Answer**: We are open Monday through Friday from 9:00 AM to 5:00 PM Eastern Time. We're closed on weekends and major holidays.

### Question: Are you open on weekends?

**Answer**: No, we are currently closed on weekends. Our regular hours are Monday through Friday, 9:00 AM to 5:00 PM. If you need to schedule an appointment, we have availability during the week.

### Question: What time do you close?

**Answer**: We close at 5:00 PM Eastern Time, Monday through Friday.

---

## Scheduling & Appointments

### Question: How do I schedule an appointment?

**Answer**: You can schedule an appointment by calling this number and following the prompts. Our AI assistant will help you find an available time slot that works for you.

### Question: How far in advance can I book?

**Answer**: You can book appointments up to 60 days in advance. We recommend booking at least 2 hours ahead to ensure availability.

### Question: Can I reschedule my appointment?

**Answer**: Yes, you can reschedule by calling us and providing your confirmation code. We ask that you provide at least 24 hours notice when possible.

### Question: What's your cancellation policy?

**Answer**: We request 24 hours notice for cancellations. You can cancel by calling us with your confirmation code. [TODO: Add your specific cancellation policy]

### Question: Will I get a reminder?

**Answer**: Yes, we send automated reminders via text message and email 24 hours before your appointment, and again 2 hours before.

---

## Services

### Question: What services do you offer?

**Answer**: We offer several services including:
- Initial Consultation (30 minutes)
- Standard Service (60 minutes)  
- Extended Session (120 minutes)

[TODO: Update with your actual services and descriptions]

### Question: How long is an appointment?

**Answer**: Appointment duration depends on the service type. Consultations are typically 30 minutes, standard services are 60 minutes, and extended sessions are 120 minutes.

### Question: Can I request a specific staff member?

**Answer**: Yes, we try to accommodate staff preferences when scheduling. Please let our system know if you have a preference.

---

## Location & Parking

### Question: Where are you located?

**Answer**: [TODO: Add your physical address and directions]

Example: "We're located at 123 Main Street, Suite 100, in downtown. We're on the corner of Main and Oak, across from the library."

### Question: Is parking available?

**Answer**: [TODO: Add parking information]

Example: "Yes, we have free parking in the lot behind our building. Visitor spaces are marked. Street parking is also available."

### Question: Are you accessible?

**Answer**: [TODO: Add accessibility information]

Example: "Yes, our facility is fully wheelchair accessible with an elevator and accessible restrooms."

---

## Pricing & Payment

### Question: How much does it cost?

**Answer**: Pricing varies by service type:
- Initial Consultation: $75
- Standard Service: $150
- Extended Session: $300

[TODO: Update with your actual pricing]

### Question: Do you accept insurance?

**Answer**: [TODO: Add insurance information]

Example: "We accept most major insurance plans. Please bring your insurance card to your appointment. We can verify coverage when you arrive."

### Question: What payment methods do you accept?

**Answer**: [TODO: Add payment methods]

Example: "We accept cash, credit cards (Visa, Mastercard, Amex), and HSA/FSA cards. Payment is due at the time of service."

---

## Preparation & What to Bring

### Question: What should I bring to my appointment?

**Answer**: [TODO: Add preparation instructions]

Example: "Please bring:
- Photo ID
- Insurance card (if applicable)
- List of current medications
- Any relevant medical records
- Your confirmation code"

### Question: How should I prepare?

**Answer**: [TODO: Add preparation instructions]

Example: "Please arrive 10 minutes early to complete any necessary paperwork. Wear comfortable clothing. Eat a light meal beforehand."

---

## Contact Information

### Question: How can I reach you?

**Answer**: You can reach us:
- Phone: [TODO: Add phone number]
- Email: [TODO: Add email]
- Website: [TODO: Add website]

### Question: What if I'm running late?

**Answer**: Please call us as soon as possible if you're running late. We'll do our best to accommodate you, but appointments may need to be rescheduled if you're more than 15 minutes late.

### Question: What if I have an emergency?

**Answer**: If you have a medical emergency, please call 911 or go to the nearest emergency room. This line is for appointment scheduling only.

---

## COVID-19 & Safety

### Question: What are your COVID policies?

**Answer**: [TODO: Add current COVID policies]

Example: "We follow CDC guidelines. Masks are optional but available. We sanitize all surfaces between appointments. If you're feeling ill, please reschedule."

### Question: Do I need to wear a mask?

**Answer**: [TODO: Update based on current policies]

---

## Technical Issues

### Question: I didn't receive my confirmation

**Answer**: If you didn't receive your confirmation code, please try calling again to verify your appointment. Make sure we have your correct phone number and email address.

### Question: The system isn't understanding me

**Answer**: I apologize for the difficulty. I can connect you with a person who can help. Would you like me to transfer you?

---

## Special Requests

### Question: Can I bring someone with me?

**Answer**: [TODO: Add guest policy]

Example: "Yes, you're welcome to bring one guest. Please let us know in advance if you need accommodations for accessibility."

### Question: Do you offer virtual appointments?

**Answer**: [TODO: Add telehealth information]

Example: "Yes, we offer virtual appointments via video call. Please mention this when scheduling."

---

## Policies & Procedures

### Question: What's your privacy policy?

**Answer**: We take your privacy seriously. All information is kept confidential and secure. We comply with HIPAA and other applicable regulations. [TODO: Add link to full privacy policy]

### Question: Do you record calls?

**Answer**: This call may be recorded for quality assurance and training purposes. Your privacy is important to us, and recordings are stored securely.

---

## Notes for Content Editors

### How to Update This Content

1. Edit this markdown file with your business information
2. Upload to S3: `make seed-faq`
3. Test with a call to verify the AI can find the information
4. The AI uses RAG (Retrieval Augmented Generation) to find relevant sections

### Content Guidelines

- Keep answers concise (under 80 words for voice)
- Use clear, simple language
- Include specific details (hours, prices, locations)
- Update regularly (quarterly review recommended)
- Test frequently asked questions

### Adding New Topics

Simply add new sections with Question/Answer format:

```markdown
### Question: Your new question here?

**Answer**: Your answer here.
```

The system will automatically index and retrieve this content.

---

**Last Updated**: [TODO: Add date]
**Next Review**: [TODO: Add date]


