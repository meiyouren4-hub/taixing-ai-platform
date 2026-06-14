#!/bin/bash
# First-time setup for beta.taixing-ai.com
set -e

echo "=== Taixing AI Platform — First Time Setup ==="
echo ""

# 1. Generate secrets
echo "1. Generating secrets..."
POSTGRES_PASS=$(openssl rand -base64 32 | tr -dc 'a-zA-Z0-9' | head -c 32)
NEO4J_PASS=$(openssl rand -base64 32 | tr -dc 'a-zA-Z0-9' | head -c 32)
JWT_SECRET=$(openssl rand -hex 32)

# 2. Create .env from template
echo "2. Creating .env.production..."
cp .env.production .env

# 3. Fill in generated secrets
echo "3. Injecting secrets..."
if [[ "$OSTYPE" == "darwin"* ]]; then
    sed -i '' "s/POSTGRES_PASSWORD=change_me_please_use_openssl_rand/POSTGRES_PASSWORD=$POSTGRES_PASS/" .env
    sed -i '' "s/NEO4J_PASSWORD=change_me_please_use_openssl_rand/NEO4J_PASSWORD=$NEO4J_PASS/" .env
    sed -i '' "s/JWT_SECRET=change_me_please_use_openssl_rand_hex_64chars/JWT_SECRET=$JWT_SECRET/" .env
else
    sed -i "s/POSTGRES_PASSWORD=change_me_please_use_openssl_rand/POSTGRES_PASSWORD=$POSTGRES_PASS/" .env
    sed -i "s/NEO4J_PASSWORD=change_me_please_use_openssl_rand/NEO4J_PASSWORD=$NEO4J_PASS/" .env
    sed -i "s/JWT_SECRET=change_me_please_use_openssl_rand_hex_64chars/JWT_SECRET=$JWT_SECRET/" .env
fi

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Next steps:"
echo "  1. Edit .env and set LLM_API_KEY=sk-your-real-key"
echo "  2. Point beta.taixing-ai.com DNS A record to your server IP"
echo "  3. Ensure ports 80 and 443 are open in firewall"
echo "  4. Run: bash deploy/deploy.sh production .env"
echo ""
echo "Generated secrets (saved in .env):"
echo "  POSTGRES_PASSWORD: $POSTGRES_PASS"
echo "  NEO4J_PASSWORD:    $NEO4J_PASS"
echo "  JWT_SECRET:        $JWT_SECRET"
