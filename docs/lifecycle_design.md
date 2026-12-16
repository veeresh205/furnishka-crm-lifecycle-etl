# CRM Lifecycle Design

## 1. Objective

The objective is to classify CRM leads and customers into lifecycle stages and assign them to the appropriate team using lead information, activities, opportunities, orders and support tickets.

The pipeline uses 16 November 2026 as the fixed business date.

## 2. Lifecycle Stages and Entry Conditions

| Lifecycle Stage     | Entry Condition                               | Responsible Team                |
| ------------------- | --------------------------------------------- | ------------------------------- |
| Service             | High-severity unresolved support ticket       | Service                         |
| Renewal             | Contract ends within the next 90 days         | Renewals                        |
| Customer Onboarding | Order placed within the last 30 days          | Customer Success                |
| Active Customer     | At least one order exists                     | Account Management              |
| Opportunity         | Open opportunity exists                       | Inside Sales / Enterprise Sales |
| Lost                | Lead status is Lost                           | Win-back                        |
| SQL                 | Lead score >= 60 or status is Qualified       | Inside Sales                    |
| MQL                 | Lead score >= 30                              | Inside Sales                    |
| Disqualified        | Lead status is Disqualified                   | Reactivation                    |
| Dormant             | No valid recorded engagement                  | Reactivation                    |
| Nurture             | Engaged lead not meeting SQL or MQL threshold | Marketing Nurture               |

## 3. Lead Scoring

Activity weights:

| Activity     | Points |
| ------------ | -----: |
| Web Visit    |      2 |
| Email Open   |      3 |
| Form Submit  |     10 |
| Call         |      8 |
| Meeting      |     15 |
| Demo Request |     20 |

The maximum score is capped at 100.

SQL threshold: 60 points.

MQL threshold: 30 points.

Future activities and invalid dates are excluded.

## 4. Routing Priority

When a lead qualifies for multiple stages, the following precedence is applied:

1. High-severity unresolved support ticket.
2. Upcoming contract renewal.
3. Recent customer onboarding.
4. Existing customer account management.
5. Open sales opportunity.
6. Lost lead win-back.
7. SQL classification.
8. MQL classification.
9. Disqualified lead reactivation.
10. Dormant or nurture classification.

This ensures customer service and renewal requirements take priority over marketing and sales activities.

## 5. Business Assumptions

1. A lead with at least one valid order is considered a customer.
   - Business question: Can cancelled orders be excluded?

2. Contracts ending within 90 days are considered renewal opportunities.
   - Business question: Should the renewal window be 60, 90 or 120 days?

3. A high-severity Open, Pending or Escalated ticket receives Service priority.
   - Business question: Should all escalated tickets receive P1 priority?

4. Company size of 500 or more employees is considered enterprise.
   - Business question: What is the official enterprise account threshold?

5. Duplicate email addresses identify the same person.
   - Business question: Should company and phone number also be considered during duplicate matching?

## 6. Team Ownership

- Inside Sales: Sales-qualified and marketing-qualified leads.
- Enterprise Sales: Large accounts with open opportunities.
- Customer Success: Recently acquired customers.
- Service: Customers with unresolved high-severity tickets.
- Renewals: Customers approaching contract expiration.
- Account Management: Existing customers.
- Win-back: Previously lost leads.
- Marketing Nurture: Leads requiring additional engagement.
- Reactivation: Dormant and disqualified leads.

## 7. Expected Outcome

The pipeline generates clean CRM data, lifecycle classifications, team-specific work queues and analytics to support better customer engagement and operational decisions.
