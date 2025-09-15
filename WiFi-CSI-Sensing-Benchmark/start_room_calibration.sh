#!/bin/bash

# WiFi-CSI Room Calibration Quick Start Script
# ============================================

echo "🏠 WiFi-CSI Room Calibration Quick Start"
echo "========================================"

# Color codes for better output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✅${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠️${NC} $1"
}

print_error() {
    echo -e "${RED}❌${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ️${NC} $1"
}

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

print_status "Python 3 found: $(python3 --version)"

# Check if required Python packages are installed
echo ""
print_info "Checking Python dependencies..."

# Check for required packages
REQUIRED_PACKAGES=("torch" "numpy" "flask" "scipy" "sklearn")
MISSING_PACKAGES=()

for package in "${REQUIRED_PACKAGES[@]}"; do
    if ! python3 -c "import $package" &> /dev/null; then
        MISSING_PACKAGES+=("$package")
    fi
done

if [ ${#MISSING_PACKAGES[@]} -eq 0 ]; then
    print_status "All required packages are installed"
else
    print_warning "Missing packages: ${MISSING_PACKAGES[*]}"
    echo ""
    print_info "Installing missing packages..."
    
    # Install missing packages
    pip3 install scikit-learn torch numpy flask flask-cors scipy requests
    
    if [ $? -eq 0 ]; then
        print_status "Packages installed successfully"
    else
        print_error "Failed to install packages. Please install manually:"
        echo "pip3 install scikit-learn torch numpy flask flask-cors scipy requests"
        exit 1
    fi
fi

# Check if model file exists
echo ""
print_info "Checking for model file..."

MODEL_FILE="wifi_sense_NTU-Fi_HAR_ResNet18_20250702_150021.pth"

if [ -f "$MODEL_FILE" ]; then
    print_status "Model file found: $MODEL_FILE"
else
    print_error "Model file not found: $MODEL_FILE"
    print_info "Please ensure the model file is in the current directory"
    exit 1
fi

# Check if calibration server file exists
if [ ! -f "wifi_sense_room_calibration_server.py" ]; then
    print_error "Calibration server file not found: wifi_sense_room_calibration_server.py"
    exit 1
fi

# Check if calibration client file exists
if [ ! -f "room_calibration_client.py" ]; then
    print_error "Calibration client file not found: room_calibration_client.py"
    exit 1
fi

print_status "All calibration files found"

echo ""
echo "🔧 Room Calibration Setup Complete!"
echo "==================================="
echo ""
print_info "To start room calibration:"
echo ""
echo "1. Start the calibration server (in terminal 1):"
echo "   ${GREEN}python3 wifi_sense_room_calibration_server.py${NC}"
echo ""
echo "2. Start the calibration client (in terminal 2):"
echo "   ${GREEN}python3 room_calibration_client.py${NC}"
echo ""
echo "3. Follow the interactive calibration process"
echo ""

# Ask if user wants to start the server now
read -p "Would you like to start the calibration server now? (y/N): " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    print_info "Starting calibration server..."
    print_warning "After the server starts, open another terminal and run:"
    print_warning "python3 room_calibration_client.py"
    echo ""
    
    # Start the calibration server
    python3 wifi_sense_room_calibration_server.py
else
    echo ""
    print_info "Calibration server not started."
    print_info "Run the commands above when you're ready to calibrate."
fi 