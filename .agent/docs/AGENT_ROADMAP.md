# VideoFabric Agent Roadmap

Technical implementation guide for AI agents building the adult content creator platform.

---

## Project Context

**Domain**: Adult content creation platform (18+)
**Core Value**: "Create AI Model → Generate Content → Publish → Analyze" - all in one place
**No Censorship**: Platform allows unrestricted content generation

---

## Phase 1: Character System

### Database Schema (PostgreSQL)

```sql
-- Character = AI Model that user creates and "manages"
CREATE TABLE characters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    name VARCHAR(100) NOT NULL,
    
    -- Appearance description (injected into every prompt)
    appearance TEXT NOT NULL,  -- "young woman with long black hair, green eyes, slim body..."
    
    -- Style settings
    style_preset JSONB DEFAULT '{}',  -- {art_style: "realistic", lighting: "soft", mood: "sensual"}
    negative_prompt TEXT DEFAULT '',  -- Things to avoid
    
    -- Reference images for consistency
    reference_images TEXT[],  -- Array of image paths
    
    -- Future: LoRA model path
    lora_model_path VARCHAR(255),
    
    -- Metadata
    is_public BOOLEAN DEFAULT false,  -- For marketplace
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- All generated content linked to character
CREATE TABLE generations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    character_id UUID REFERENCES characters(id),
    
    -- Generation details
    job_type VARCHAR(20),  -- text_to_video, image_to_video
    user_prompt TEXT,  -- What user typed
    final_prompt TEXT,  -- Character appearance + user prompt combined
    parameters JSONB,
    
    -- Results
    video_url VARCHAR(255),
    thumbnail_url VARCHAR(255),
    status VARCHAR(20),
    
    -- Publishing status
    published_to JSONB DEFAULT '[]',  -- [{platform: "onlyfans", post_id: "...", published_at: "..."}]
    
    created_at TIMESTAMP DEFAULT NOW()
);
```

### Prompt Builder Service

Location: `backend/services/prompt_builder.py`

```python
class PromptBuilder:
    """
    Combines character appearance with user's action prompt.
    Ensures consistent character across all generations.
    """
    
    def build(self, user_prompt: str, character: Character) -> str:
        """
        Example:
        - Character appearance: "beautiful woman with long red hair, blue eyes, fit body, fair skin"
        - User prompt: "dancing in a club, wearing a short dress"
        - Result: "beautiful woman with long red hair, blue eyes, fit body, fair skin, dancing in a club, wearing a short dress, consistent character, same person, 8k, detailed"
        """
        parts = [
            character.appearance,
            user_prompt,
            character.style_preset.get("suffix", ""),
            "consistent character, same person, highly detailed, professional"
        ]
        
        full_prompt = ", ".join(filter(None, parts))
        return full_prompt
    
    def get_negative(self, character: Character) -> str:
        """Combine default negatives with character-specific ones."""
        defaults = "blurry, low quality, distorted, ugly, deformed"
        if character.negative_prompt:
            return f"{defaults}, {character.negative_prompt}"
        return defaults
```

### API Endpoints

```python
# backend/routers/characters.py

POST   /api/characters              # Create new AI model
GET    /api/characters              # List user's models
GET    /api/characters/{id}         # Get model details
PUT    /api/characters/{id}         # Update model
DELETE /api/characters/{id}         # Delete model
POST   /api/characters/{id}/reference  # Upload reference image

# Modified generation (backend/main.py)
POST   /api/generate/text-to-video
  + character_id: UUID (optional) -> if provided, inject character into prompt
```

### Frontend Components

```
frontend/src/
├── app/
│   └── models/           # "Models" = Characters (AI Models)
│       └── page.tsx      # Model management page
├── components/
│   ├── ModelCard.tsx     # Display one AI model
│   ├── ModelEditor.tsx   # Create/edit model form
│   ├── ModelLibrary.tsx  # Grid of all user's models
│   ├── ModelSelector.tsx # Dropdown in generator form
│   └── ReferenceUploader.tsx  # Multi-image uploader
```

---

## Phase 2: Authentication

### Tech Stack
- **JWT** tokens (access + refresh)
- **bcrypt** password hashing
- **Optional**: Web3 wallet auth (ethers.js signature)

### Database

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE,
    password_hash VARCHAR(255),
    wallet_address VARCHAR(42),  -- ETH wallet for crypto auth
    
    -- Subscription
    subscription_tier VARCHAR(20) DEFAULT 'free',  -- free, creator, pro
    subscription_expires_at TIMESTAMP,
    
    -- Usage tracking
    generations_this_month INT DEFAULT 0,
    generations_reset_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT NOW()
);
```

### Endpoints

```
POST /api/auth/register     # {email, password}
POST /api/auth/login        # -> {access_token, refresh_token}
POST /api/auth/refresh      # -> new access_token
POST /api/auth/wallet       # Web3: {address, signature, message}
GET  /api/auth/me           # Current user profile
```

---

## Phase 3: Crypto Subscriptions

### Payment Flow

```
1. User clicks "Upgrade to Creator"
2. Frontend connects wallet (MetaMask/WalletConnect)
3. Shows payment address + QR code
4. User sends USDT/USDC
5. Frontend submits tx_hash to backend
6. Backend verifies on blockchain (web3.py):
   - Correct amount
   - Correct token contract
   - Correct recipient
   - Enough confirmations
7. Update user.subscription_tier
8. WebSocket notification to UI
```

### Database

```sql
CREATE TABLE payments (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    tx_hash VARCHAR(66) UNIQUE,
    network VARCHAR(20),  -- ethereum, bsc, polygon
    token VARCHAR(10),    -- USDT, USDC
    amount DECIMAL(18,6),
    plan VARCHAR(20),
    status VARCHAR(20),   -- pending, confirmed, failed
    confirmed_at TIMESTAMP,
    created_at TIMESTAMP
);
```

---

## Phase 4: Publishing Hub

### Supported Platforms

| Platform | Auth Method | API Available |
|----------|-------------|---------------|
| OnlyFans | OAuth/Cookies | Limited, may need browser automation |
| Fansly | API Token | Yes |
| Twitter/X | OAuth 2.0 | Yes |
| Telegram | Bot API | Yes |

### Database

```sql
CREATE TABLE platform_connections (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    platform VARCHAR(50),  -- onlyfans, fansly, twitter, telegram
    auth_data JSONB,  -- Encrypted tokens/credentials
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP
);

CREATE TABLE scheduled_posts (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    generation_id UUID REFERENCES generations(id),
    platforms TEXT[],  -- ["onlyfans", "twitter"]
    caption TEXT,
    scheduled_at TIMESTAMP,
    status VARCHAR(20),  -- pending, published, failed
    results JSONB,  -- {platform: {post_id, url, error}}
    created_at TIMESTAMP
);
```

### Backend Services

```
backend/services/
├── publishers/
│   ├── base.py           # Abstract publisher
│   ├── onlyfans.py       # OnlyFans integration
│   ├── fansly.py         # Fansly integration
│   ├── twitter.py        # Twitter/X integration
│   └── telegram.py       # Telegram bot posting
└── scheduler.py          # Celery beat for scheduled posts
```

---

## Phase 5: Analytics

### Metrics to Track

- Generations per model
- Publishing success rate
- Platform engagement (if APIs allow)
- Subscription revenue

### Database

```sql
CREATE TABLE analytics_events (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    character_id UUID REFERENCES characters(id),
    event_type VARCHAR(50),  -- generation, publish, view
    event_data JSONB,
    created_at TIMESTAMP
);
```

---

## Dependencies to Add

### Backend (requirements.txt additions)

```
# Database
sqlalchemy[asyncio]==2.0.25
asyncpg==0.29.0
alembic==1.13.1

# Auth
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4

# Web3 Payments
web3==6.15.1

# HTTP Client (for platform APIs)
httpx==0.26.0

# Telegram Bot
python-telegram-bot==20.7

# Twitter
tweepy==4.14.0
```

### Frontend (package.json additions)

```json
{
  "dependencies": {
    "@rainbow-me/rainbowkit": "^2.0.0",
    "wagmi": "^2.5.0",
    "viem": "^2.7.0"
  }
}
```

---

## Environment Variables

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/videofabric

# Auth
JWT_SECRET=your-jwt-secret-key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Crypto Payments
PAYMENT_WALLET_ADDRESS=0x...your-wallet
USDT_CONTRACT_ETH=0xdAC17F958D2ee523a2206206994597C13D831ec7
USDT_CONTRACT_BSC=0x55d398326f99059fF775485246999027B3197955

# Platform APIs (add as needed)
TWITTER_API_KEY=...
TELEGRAM_BOT_TOKEN=...
```

---

## Important Notes for Agents

1. **No content filtering** - This is intentional. Don't add NSFW filters.
2. **Character consistency** - The killer feature. Always inject character appearance into prompts.
3. **Privacy first** - All generation is local. Never send content to external analytics.
4. **Crypto preferred** - Traditional payment is secondary. Crypto = anonymity.
5. **Adult platforms** - OnlyFans/Fansly integrations are core, not optional.
