#!/bin/bash
"""
Transfer Script for Raspberry Pi Deployment

This script helps transfer robot control files to a Raspberry Pi
via SCP and sets up the environment.
"""

# Configuration
PI_USER="pi"
PI_HOST=""
PI_TARGET_DIR="/home/pi/hambot-labs"
SOURCE_DIR="$(dirname "$0")/.."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if scp is available
check_scp() {
    if ! command -v scp &> /dev/null; then
        print_error "scp command not found. Please install openssh-client."
        exit 1
    fi
}

# Function to check if rsync is available (optional, better than scp)
check_rsync() {
    if command -v rsync &> /dev/null; then
        return 0
    else
        return 1
    fi
}

# Function to get Raspberry Pi IP address
get_pi_address() {
    if [ -z "$PI_HOST" ]; then
        echo "Enter Raspberry Pi IP address or hostname:"
        read -r PI_HOST
    fi
    
    if [ -z "$PI_HOST" ]; then
        print_error "No Raspberry Pi address provided"
        exit 1
    fi
}

# Function to test connection to Pi
test_connection() {
    print_status "Testing connection to $PI_USER@$PI_HOST..."
    
    if ssh -o ConnectTimeout=5 -o BatchMode=yes "$PI_USER@$PI_HOST" exit 2>/dev/null; then
        print_status "Connection successful"
        return 0
    else
        print_warning "Cannot connect to $PI_USER@$PI_HOST"
        print_warning "Make sure:"
        print_warning "1. SSH is enabled on the Raspberry Pi"
        print_warning "2. The IP address/hostname is correct"
        print_warning "3. SSH keys are set up or you can enter password"
        return 1
    fi
}

# Function to create directories on Pi
create_directories() {
    print_status "Creating directories on Raspberry Pi..."
    
    ssh "$PI_USER@$PI_HOST" "mkdir -p $PI_TARGET_DIR/robot_control $PI_TARGET_DIR/utils $PI_TARGET_DIR/examples $PI_TARGET_DIR/transfer_scripts"
    
    if [ $? -eq 0 ]; then
        print_status "Directories created successfully"
    else
        print_error "Failed to create directories"
        exit 1
    fi
}

# Function to transfer files
transfer_files() {
    print_status "Transferring files to Raspberry Pi..."
    
    if check_rsync; then
        print_status "Using rsync for file transfer..."
        rsync -avz --progress \
            --exclude='.git' \
            --exclude='__pycache__' \
            --exclude='*.pyc' \
            --exclude='.pytest_cache' \
            "$SOURCE_DIR/" "$PI_USER@$PI_HOST:$PI_TARGET_DIR/"
    else
        print_status "Using scp for file transfer..."
        scp -r "$SOURCE_DIR/robot_control" "$PI_USER@$PI_HOST:$PI_TARGET_DIR/"
        scp -r "$SOURCE_DIR/utils" "$PI_USER@$PI_HOST:$PI_TARGET_DIR/"
        scp -r "$SOURCE_DIR/examples" "$PI_USER@$PI_HOST:$PI_TARGET_DIR/"
        scp -r "$SOURCE_DIR/transfer_scripts" "$PI_USER@$PI_HOST:$PI_TARGET_DIR/"
        scp "$SOURCE_DIR/requirements.txt" "$PI_USER@$PI_HOST:$PI_TARGET_DIR/" 2>/dev/null || true
        scp "$SOURCE_DIR/README.md" "$PI_USER@$PI_HOST:$PI_TARGET_DIR/" 2>/dev/null || true
    fi
    
    if [ $? -eq 0 ]; then
        print_status "Files transferred successfully"
    else
        print_error "File transfer failed"
        exit 1
    fi
}

# Function to install dependencies on Pi
install_dependencies() {
    print_status "Installing Python dependencies on Raspberry Pi..."
    
    ssh "$PI_USER@$PI_HOST" "cd $PI_TARGET_DIR && pip3 install -r requirements.txt" 2>/dev/null || {
        print_warning "requirements.txt not found or pip install failed"
        print_status "Installing RPi.GPIO manually..."
        ssh "$PI_USER@$PI_HOST" "pip3 install RPi.GPIO"
    }
}

# Function to set up GPIO permissions
setup_gpio_permissions() {
    print_status "Setting up GPIO permissions..."
    
    ssh "$PI_USER@$PI_HOST" "sudo usermod -a -G gpio $PI_USER" 2>/dev/null || {
        print_warning "Failed to add user to gpio group"
        print_warning "You may need to run robot scripts with sudo"
    }
}

# Function to test the installation
test_installation() {
    print_status "Testing installation on Raspberry Pi..."
    
    ssh "$PI_USER@$PI_HOST" "cd $PI_TARGET_DIR && python3 -c 'import robot_control; print(\"Robot control module imported successfully\")'"
    
    if [ $? -eq 0 ]; then
        print_status "Installation test passed"
    else
        print_warning "Installation test failed - check Python path and dependencies"
    fi
}

# Main function
main() {
    echo "Hambot Labs - Raspberry Pi Transfer Script"
    echo "=========================================="
    
    check_scp
    get_pi_address
    
    if ! test_connection; then
        print_error "Cannot establish connection to Raspberry Pi"
        exit 1
    fi
    
    create_directories
    transfer_files
    install_dependencies
    setup_gpio_permissions
    test_installation
    
    print_status "Transfer completed successfully!"
    print_status "Files are now available at $PI_TARGET_DIR on the Raspberry Pi"
    print_status ""
    print_status "To run examples:"
    print_status "ssh $PI_USER@$PI_HOST"
    print_status "cd $PI_TARGET_DIR/examples"
    print_status "python3 basic_movement.py"
}

# Run main function
main "$@"