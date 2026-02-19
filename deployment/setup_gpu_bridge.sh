#!/bin/bash
set -e

# Configuration
RUNPOD_IP="103.196.86.97"
RUNPOD_PORT="10205"
VPS_IP="188.166.93.241"

echo "🌉 Building Bridge: User Mac <-> RunPod <-> VPS"

# 1. Generate Key on RunPod (if not exists)
echo "1. Generating SSH Key on RunPod..."
ssh -p $RUNPOD_PORT root@$RUNPOD_IP "test -f ~/.ssh/id_ed25519 || ssh-keygen -t ed25519 -N '' -f ~/.ssh/id_ed25519"

# 2. Get Public Key
echo "2. Fetching RunPod Public Key..."
PUBKEY=$(ssh -p $RUNPOD_PORT root@$RUNPOD_IP "cat ~/.ssh/id_ed25519.pub")
echo "   Key: $PUBKEY"

# 3. Authorize on VPS
echo "3. Authorizing RunPod on VPS..."
ssh root@$VPS_IP "mkdir -p ~/.ssh && grep -qF '$PUBKEY' ~/.ssh/authorized_keys || echo '$PUBKEY' >> ~/.ssh/authorized_keys"

# 4. Copy Connection Script to RunPod
echo "4. Uploading Setup Script..."
scp -P $RUNPOD_PORT deployment/connect_gpu.sh root@$RUNPOD_IP:/root/

# 5. Execute Setup on RunPod
echo "5. Launching GPU Worker..."
ssh -p $RUNPOD_PORT root@$RUNPOD_IP "bash /root/connect_gpu.sh"

echo "🎉 SUCCESS! GPU is connected to VPS and processing jobs."
