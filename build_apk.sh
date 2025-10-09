#!/bin/bash
# Build APK script for Project NT

echo "🚀 Building Project NT APK..."
echo "=========================================="

# Check if buildozer is installed
if ! command -v buildozer &> /dev/null; then
    echo "❌ Buildozer not found. Installing..."
    pip install buildozer
fi

# Check if Android SDK is available
if [ -z "$ANDROID_SDK_ROOT" ]; then
    echo "⚠️ ANDROID_SDK_ROOT not set"
    echo "💡 Make sure Android SDK is installed"
fi

# Clean previous builds
echo "🧹 Cleaning previous builds..."
buildozer android clean

# Download dependencies
echo "📦 Downloading dependencies..."
buildozer android update

# Build debug APK
echo "🔨 Building APK (this will take a while)..."
buildozer -v android debug

# Check if build was successful
if [ -f "bin/projectnt-1.0.0-debug.apk" ]; then
    echo "✅ APK built successfully!"
    echo "📱 APK location: bin/projectnt-1.0.0-debug.apk"
    echo ""
    echo "To install on device:"
    echo "  adb install bin/projectnt-1.0.0-debug.apk"
    echo ""
    echo "Or transfer to device and install manually"
else
    echo "❌ APK build failed!"
    echo "Check buildozer.spec and dependencies"
    exit 1
fi
