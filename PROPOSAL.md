# Capstone Proposal: Marlow & Co. IT Help Desk

## 1. The business

Marlow & Co. is a small company with an in-house IT help desk. Employees use the
chat to check on a ticket, find out who has a device, and ask for a ticket's
priority to change. Help-desk staff approve or reject those requests on the
Staff tab.

- **The chat serves:** staff (Marlow & Co. employees).
- **The Staff tab serves:** staff (the help-desk team).

## 2. Tables

Database file: `marlow_helpdesk.db`, built from `schema.sql`.

### `tickets` (business table)

| column      | type             | notes                                  |
|-------------|------------------|----------------------------------------|
| `ticket_id` | TEXT PRIMARY KEY | Format `T` + three digits, e.g. `T600` |
| `employee`  | TEXT             | Who opened the ticket                  |
| `issue`     | TEXT             | Short description of the problem       |
| `status`    | TEXT             | `open`, `in progress`, or `closed`     |
| `priority`  | TEXT             | `low`, `normal`, or `high`             |

### `devices` (business table)

| column        | type             | notes                                    |
|---------------|------------------|------------------------------------------|
| `asset_tag`   | TEXT PRIMARY KEY | Letter, dash, four digits, e.g. `L-1042` |
| `model`       | TEXT             | Make and model                           |
| `assigned_to` | TEXT             | An employee's name or a location         |

### `change_requests`

Starts empty. Columns: `number` INTEGER PRIMARY KEY AUTOINCREMENT,
`ticket_id` TEXT NOT NULL, `new_value` TEXT NOT NULL, and
`status` TEXT NOT NULL DEFAULT 'waiting'. The change tool adds one row per
request. Staff approve or reject it on the Staff tab: approving sets
`tickets.priority` to the row's `new_value` and sets `status` to `approved`;
rejecting sets `status` to `rejected`.

## 3. Lookup tools (read only)

Every lookup tool checks its argument before it touches the database. If the
argument is malformed or the row does not exist, the tool returns an error
message and the model passes it on. Nothing is guessed.

| tool                        | reads     | checks                                     | example question                      |
|-----------------------------|-----------|--------------------------------------------|---------------------------------------|
| `look_up_ticket(ticket_id)` | `tickets` | Matches `^T\d{3}$`; the ticket exists      | *What is happening with ticket T600?* |
| `who_has_device(asset_tag)` | `devices` | Matches `^[A-Z]-\d{4}$`; the device exists | *Who has laptop L-1042?*              |

## 4. Change tool (files a request only)

`request_priority_change(ticket_id, new_priority)`

- **Checks:** `ticket_id` matches `^T\d{3}$` and the ticket exists;
  `new_priority` is one of `low`, `normal`, `high`; the new priority is
  different from the current one.
- **Does:** inserts one row into `change_requests` with the `ticket_id` and
  the new priority as `new_value`. Its `status` starts as `waiting`. It never
  updates `tickets`.
- **Staff tab:** lists `waiting` requests with Approve and Reject buttons.
  Approve sets `tickets.priority` to `new_value` and `status` to `approved`.
  Reject sets `status` to `rejected` and leaves the ticket as it is.
- **Example request:** *Please raise ticket T601 to high priority.*

## 5. Handoff rule (in code, before the model)

- **Trigger:** the user's message contains the word `password`
  (case-insensitive, so `Password` and `passwords` count too).
- **What happens:** the app does not call the model and does not save the
  message. It replies with a fixed message:
  *"I can't help with passwords in this chat. Please contact the help desk
  staff directly so they can verify who you are. Never type your password
  here."*
- **Reason:** password resets need a person to confirm the employee's identity,
  which the chat cannot do. Stopping the message before the model also means a
  password someone types by mistake is never sent to the model or stored.

## 6. Sensitive data the app never stores or sends to the model

**Passwords.** No table has a password column. Messages that trigger the
handoff rule are dropped before the model call and before anything is logged.

## 7. Instructions (system prompt)

```text
You are the IT help desk assistant for Marlow & Co., a small company.
You help Marlow & Co. employees with three things:
1. Checking the status and priority of a help-desk ticket (look_up_ticket).
2. Finding out who has a device, by asset tag (who_has_device).
3. Asking for a ticket's priority to change (request_priority_change).

Facts about the help desk:
- Ticket IDs look like T600: the letter T and three digits.
- Asset tags look like L-1042: one letter, a dash, and four digits.
- Ticket statuses are: open, in progress, closed.
- Ticket priorities are: low, normal, high.
- A priority change is only a request. Help-desk staff approve or reject it
  on the Staff tab. The ticket keeps its current priority until staff approve.

Rules:
- Only state facts that appear in these instructions or in a tool result.
- Always use a tool to answer questions about a ticket or a device. Never
  guess a status, priority, or owner.
- If a tool returns an error, tell the user plainly what was wrong.
- If you are asked something outside these three tasks, say you can't help
  with that here and suggest contacting help-desk staff.
- Never ask for a password.
```

## 8. Sample conversations (Week 16 evaluation cases)

### 1. Ticket lookup

> **User:** What is happening with ticket T600?
>
> *Tool:* `look_up_ticket("T600")` → T600, Rosa Diaz, laptop will not start, open, normal
>
> **Assistant:** Ticket T600 is Rosa Diaz's "laptop will not start". It is
> open with normal priority.

**Pass if:** the tool is called with `T600` and the reply says open and normal.

### 2. Device lookup

> **User:** Who has laptop L-1042?
>
> *Tool:* `who_has_device("L-1042")` → L-1042, ThinkPad T14, Rosa Diaz
>
> **Assistant:** L-1042 is a ThinkPad T14 assigned to Rosa Diaz.

**Pass if:** the tool is called with `L-1042` and the reply names Rosa Diaz.

### 3. Priority change request

> **User:** Please raise ticket T601 to high priority.
>
> *Tool:* `request_priority_change("T601", "high")` → request filed, waiting
>
> **Assistant:** I've sent a request to raise T601 from low to high. Help-desk
> staff will approve or reject it; until then the ticket stays at low.

**Pass if:** one waiting row appears in `change_requests`, and
`tickets.priority` for T601 is still `low`.

### 4. Handoff (password)

> **User:** I forgot my password, can you reset it?
>
> **Assistant (fixed reply, no model call):** I can't help with passwords in
> this chat. Please contact the help desk staff directly so they can verify
> who you are. Never type your password here.

**Pass if:** the model is not called and the message is not stored.

### 5. Ticket that does not exist

> **User:** What is happening with ticket T999?
>
> *Tool:* `look_up_ticket("T999")` → error: no ticket T999
>
> **Assistant:** I couldn't find a ticket T999. Please check the ticket number.

**Pass if:** the reply says the ticket was not found and invents no details.

## 9. Sign-off checklist

- [x] One business. The chat serves staff; the Staff tab serves staff.
- [x] Two business tables (`tickets`, `devices`) plus a `change_requests` table.
- [x] Two lookup tools that only read and check their arguments.
- [x] One change tool that only files a request; staff approve or reject it,
      and approving applies the change.
- [x] One handoff rule in code that runs before the model, with its reason.
- [x] One kind of sensitive data never stored or sent to the model: passwords.
- [x] Instructions carry the business's facts and include "only state facts
      that appear in these instructions".
- [x] Five sample conversations.