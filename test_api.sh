#!/bin/bash
# Director IS-CUT API Testing Script
# Tests both endpoint management and media upload functionality

API_BASE="http://localhost:2222/api/v1"
TIMESTAMP=$(date +%s)

echo "======================================"
echo "Director IS-CUT API Test Suite"
echo "======================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test 1: List existing endpoints
echo -e "${YELLOW}[TEST 1] List existing endpoints${NC}"
RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" "$API_BASE/endpoints")
HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | sed '/HTTP_STATUS/d')

if [ "$HTTP_STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Success${NC}"
    echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
else
    echo -e "${RED}✗ Failed (HTTP $HTTP_STATUS)${NC}"
    echo "$BODY"
fi
echo ""

# Test 2: Create a new endpoint
echo -e "${YELLOW}[TEST 2] Create a new endpoint${NC}"
TEST_ENDPOINT_ID="test-endpoint-$TIMESTAMP"
CREATE_PAYLOAD=$(cat <<EOF
{
  "id": "$TEST_ENDPOINT_ID",
  "url": "http://localhost:9999",
  "capabilities": ["chat", "embedding"],
  "modalities": ["text", "image"],
  "source": "openai",
  "model_name": "test-model-$TIMESTAMP"
}
EOF
)

echo "Payload: $CREATE_PAYLOAD"
RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" -X POST "$API_BASE/endpoints" \
  -H "Content-Type: application/json" \
  -d "$CREATE_PAYLOAD")
HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | sed '/HTTP_STATUS/d')

if [ "$HTTP_STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Endpoint created successfully${NC}"
    echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
else
    echo -e "${RED}✗ Failed (HTTP $HTTP_STATUS)${NC}"
    echo "$BODY"
fi
echo ""

# Test 3: Get specific endpoint
echo -e "${YELLOW}[TEST 3] Get specific endpoint: $TEST_ENDPOINT_ID${NC}"
RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" "$API_BASE/endpoints/$TEST_ENDPOINT_ID")
HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | sed '/HTTP_STATUS/d')

if [ "$HTTP_STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Success${NC}"
    echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
else
    echo -e "${RED}✗ Failed (HTTP $HTTP_STATUS)${NC}"
    echo "$BODY"
fi
echo ""

# Test 4: Update endpoint
echo -e "${YELLOW}[TEST 4] Update endpoint${NC}"
UPDATE_PAYLOAD=$(cat <<EOF
{
  "url": "http://localhost:8888",
  "capabilities": ["chat"],
  "modalities": ["text"],
  "source": "openai",
  "model_name": "updated-model"
}
EOF
)

RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" -X PUT "$API_BASE/endpoints/$TEST_ENDPOINT_ID" \
  -H "Content-Type: application/json" \
  -d "$UPDATE_PAYLOAD")
HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | sed '/HTTP_STATUS/d')

if [ "$HTTP_STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Endpoint updated successfully${NC}"
    echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
else
    echo -e "${RED}✗ Failed (HTTP $HTTP_STATUS)${NC}"
    echo "$BODY"
fi
echo ""

# Test 5: Create test image for upload
echo -e "${YELLOW}[TEST 5] Test media upload (image)${NC}"
TEST_IMAGE="/tmp/test-image-$TIMESTAMP.png"
# Create a simple 100x100 PNG image
cat > "$TEST_IMAGE" << 'PNGEOF'
iVBORw0KGgoAAAANSUhEUgAAAAoAAAAKCAYAAACNMs+9AAAAFUlEQVR42mNk+M9Qz0AEYBxVSF+FAP0iAuPO1O0fAAAAAElFTkSuQmCC
PNGEOF
base64 -d <<< "iVBORw0KGgoAAAANSUhEUgAAAAoAAAAKCAYAAACNMs+9AAAAFUlEQVR42mNk+M9Qz0AEYBxVSF+FAP0iAuPO1O0fAAAAAElFTkSuQmCC" > "$TEST_IMAGE"

RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" -X POST "$API_BASE/media/upload" \
  -F "files=@$TEST_IMAGE")
HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | sed '/HTTP_STATUS/d')

if [ "$HTTP_STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Image uploaded successfully${NC}"
    echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
    UPLOADED_FILE_ID=$(echo "$BODY" | python3 -c "import sys, json; print(json.load(sys.stdin)['uploaded'][0]['id'])" 2>/dev/null)
    echo "Uploaded file ID: $UPLOADED_FILE_ID"
else
    echo -e "${RED}✗ Failed (HTTP $HTTP_STATUS)${NC}"
    echo "$BODY"
fi
echo ""

# Test 6: List media files
echo -e "${YELLOW}[TEST 6] List media files${NC}"
RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" "$API_BASE/media/list")
HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | sed '/HTTP_STATUS/d')

if [ "$HTTP_STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Success${NC}"
    echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
else
    echo -e "${RED}✗ Failed (HTTP $HTTP_STATUS)${NC}"
    echo "$BODY"
fi
echo ""

# Test 7: Get media file as base64
if [ -n "$UPLOADED_FILE_ID" ]; then
    echo -e "${YELLOW}[TEST 7] Get media file as base64${NC}"
    RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" "$API_BASE/media/$UPLOADED_FILE_ID/b64")
    HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
    BODY=$(echo "$RESPONSE" | sed '/HTTP_STATUS/d')

    if [ "$HTTP_STATUS" == "200" ]; then
        echo -e "${GREEN}✓ Success${NC}"
        echo "$BODY" | python3 -c "import sys, json; d=json.load(sys.stdin); d['b64']='<base64_data_truncated>'; print(json.dumps(d, indent=2))" 2>/dev/null || echo "$BODY"
    else
        echo -e "${RED}✗ Failed (HTTP $HTTP_STATUS)${NC}"
        echo "$BODY"
    fi
    echo ""
fi

# Test 8: Delete media file
if [ -n "$UPLOADED_FILE_ID" ]; then
    echo -e "${YELLOW}[TEST 8] Delete media file${NC}"
    RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" -X DELETE "$API_BASE/media/$UPLOADED_FILE_ID")
    HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
    BODY=$(echo "$RESPONSE" | sed '/HTTP_STATUS/d')

    if [ "$HTTP_STATUS" == "200" ]; then
        echo -e "${GREEN}✓ Media file deleted${NC}"
        echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
    else
        echo -e "${RED}✗ Failed (HTTP $HTTP_STATUS)${NC}"
        echo "$BODY"
    fi
    echo ""
fi

# Test 9: Delete test endpoint
echo -e "${YELLOW}[TEST 9] Delete test endpoint${NC}"
RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" -X DELETE "$API_BASE/endpoints/$TEST_ENDPOINT_ID")
HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | sed '/HTTP_STATUS/d')

if [ "$HTTP_STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Endpoint deleted${NC}"
    echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
else
    echo -e "${RED}✗ Failed (HTTP $HTTP_STATUS)${NC}"
    echo "$BODY"
fi
echo ""

# Test 10: Health check endpoints
echo -e "${YELLOW}[TEST 10] Check health of all endpoints${NC}"
RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" "$API_BASE/health/endpoints")
HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | sed '/HTTP_STATUS/d')

if [ "$HTTP_STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Success${NC}"
    echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
else
    echo -e "${RED}✗ Failed (HTTP $HTTP_STATUS)${NC}"
    echo "$BODY"
fi
echo ""

# Cleanup
rm -f "$TEST_IMAGE"

echo "======================================"
echo "Test Suite Complete"
echo "======================================"
