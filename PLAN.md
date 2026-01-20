# E-Helper: AI Discord Bot for University E-Board

## Overview
A simple, cost-effective Discord bot for your AI club's executive board that answers questions using knowledge stored in `.txt` files. Uses OpenAI's Responses API and deploys to Google Cloud Run with **true scale-to-zero**.

---

## Architecture Decision: HTTP Interactions (Not WebSocket)

### The Problem with Traditional Discord Bots
Traditional Discord bots use **WebSocket connections** that must stay open 24/7. This means:
- Cloud Run's "Always-On CPU" mode (~$20/month minimum)
- Cannot use scale-to-zero

### The Solution: HTTP-Based Slash Commands
Discord supports an **HTTP interactions endpoint** where:
1. User types `/ask How do I send an email?`
2. Discord sends HTTP POST to your Cloud Run URL
3. Bot processes and responds
4. Cloud Run scales back to zero

**Cost: Essentially FREE** for low-traffic club usage (Cloud Run free tier: 2M requests/month)

---

## Tech Stack

| Component | Choice | Why |
|-----------|--------|-----|
| **Language** | Python 3.11+ | Simple, fast development |
| **Web Framework** | FastAPI | Async, fast, minimal boilerplate |
| **Discord** | `discord-interactions` | Official library for HTTP signature verification |
| **AI** | OpenAI Responses API | Latest API, better performance, lower cost |
| **Hosting** | Google Cloud Run | Scale-to-zero, free tier |
| **Container** | Docker | Required for Cloud Run |

---

## Project Structure

```
eBoard_Discord_Bot/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app + Discord interaction handler
│   ├── bot.py               # Bot logic + OpenAI integration
│   └── knowledge.py         # Load and manage .txt files
├── knowledge/
│   ├── contacts.txt         # Advisor, officers, etc.
│   ├── resources.txt        # Links to posters, templates, drives
│   ├── procedures.txt       # How to send emails, book rooms, etc.
│   └── faq.txt              # Common questions
├── Dockerfile
├── requirements.txt
├── .env.example
├── register_commands.py     # One-time script to register slash commands
└── README.md
```

---

## Implementation Plan

### Phase 1: Core Bot Setup
1. Create FastAPI app with health check endpoint
2. Implement Discord interaction verification (Ed25519 signatures)
3. Handle PING/PONG for Discord endpoint validation
4. Create `/ask` slash command handler

### Phase 2: Knowledge System
1. Create knowledge loader that reads all `.txt` files from `knowledge/` directory
2. Build system prompt that injects all knowledge into context
3. Format knowledge for optimal AI comprehension

### Phase 3: OpenAI Integration
1. Integrate OpenAI Responses API
2. Create conversation handler with system prompt
3. Add graceful error handling

### Phase 4: Deployment
1. Create Dockerfile
2. Set up Google Cloud Run
3. Configure environment variables
4. Register Discord slash commands
5. Set interactions endpoint URL in Discord Developer Portal

### Phase 5: Knowledge Files
1. Create template `.txt` files
2. Document format for easy editing by e-board members

---

## Slash Commands

| Command | Description |
|---------|-------------|
| `/ask [question]` | Ask E-Helper anything about e-board operations |
| `/resources` | List all available resources and links |
| `/contacts` | Show key contacts |

---

## Example Knowledge File Format

**knowledge/contacts.txt:**
```
# Club Contacts

## Faculty Advisor
- Name: Dr. Jane Smith
- Email: jsmith@university.edu
- Office: Engineering Building 301
- Office Hours: Tuesday/Thursday 2-4pm

## President
- Name: Alex Johnson
- Email: ajohnson@university.edu
- Discord: @alexj

## Treasurer
- Name: Sam Lee
- Email: slee@university.edu
- For reimbursements, contact Sam with receipts
```

**knowledge/resources.txt:**
```
# Resources & Links

## Design Assets
- Club Logo: https://drive.google.com/...
- Poster Template (Canva): https://canva.com/...
- Slide Template: https://docs.google.com/...

## Communication
- Mailing List Admin: https://groups.google.com/...
- To send email to all members: Log into groups.google.com with club account, compose new message

## Event Planning
- Room Booking Form: https://university.edu/rooms
- Catering Request: https://university.edu/catering
```

---

## Cost Estimate

| Service | Monthly Cost |
|---------|--------------|
| Google Cloud Run | **$0** (free tier: 2M requests) |
| OpenAI API | **~$1-5** (depending on usage, gpt-4o-mini is very cheap) |
| **Total** | **~$1-5/month** |

---

## Cold Start Consideration

Cloud Run scale-to-zero means ~2-3 second cold start on first request after idle period. Options:
1. **Accept it** - Users see "E-Helper is thinking..." for a few seconds (recommended for club use)
2. **Minimum instances = 1** - No cold start but ~$5-10/month
3. **Cloud Scheduler ping** - Free workaround, ping every 5 min to keep warm

**Recommendation:** Accept cold starts. Discord allows deferred responses, so we can acknowledge immediately and respond within 15 minutes.

---

## Security

- Discord interactions use Ed25519 signature verification (built-in)
- OpenAI API key stored as Cloud Run secret
- Discord bot token stored as Cloud Run secret
- No database = no data to breach

---

## Next Steps

1. [ ] Set up Discord Application in Developer Portal
2. [ ] Create the FastAPI application
3. [ ] Implement Discord interaction handling
4. [ ] Add OpenAI Responses API integration
5. [ ] Create knowledge loading system
6. [ ] Write Dockerfile
7. [ ] Deploy to Cloud Run
8. [ ] Register slash commands
9. [ ] Create initial knowledge files
10. [ ] Test and iterate

---

## Sources & References

- [OpenAI Responses API](https://platform.openai.com/docs/api-reference/responses)
- [Discord Interactions Endpoint](https://discord.com/developers/docs/interactions/receiving-and-responding)
- [discord-interactions-python](https://github.com/discord/discord-interactions-python)
- [Google Cloud Run](https://cloud.google.com/run)
- [Flask Discord Interactions Example](https://github.com/LiBa001/discord-interactions-example)
