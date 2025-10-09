[app]
title = Project NT
package.name = project_nt_by_jithu
package.domain = org.projectnt

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,json

version = 1.0.0
requirements = 
    python3,
    kivy==2.3.0,
    openssl,
    cryptography,
    qrcode,
    pillow,
    pyjnius,
    android,
    audiostream,
    openssl,
    libffi,
    hostpython3

orientation = portrait
fullscreen = 0

# Android specific
android.api = 33
android.minapi = 21
android.ndk = 25b
android.sdk = 33
android.ndk_api = 21
android.allow_backup = true
android.gradle_dependencies = 'com.android.support:multidex:1.0.3'

# Permissions
android.permissions = 
    CAMERA,
    RECORD_AUDIO, 
    READ_EXTERNAL_STORAGE,
    WRITE_EXTERNAL_STORAGE,
    INTERNET,
    ACCESS_NETWORK_STATE,
    WAKE_LOCK,
    MODIFY_AUDIO_SETTINGS,
    BLUETOOTH,
    ACCESS_WIFI_STATE

# Features
android.features = 
    android.hardware.camera,
    android.hardware.camera.autofocus,
    android.hardware.microphone

# Archs
android.arch = arm64-v8a, armeabi-v7a

# Presplash
presplash.filename = %(source.dir)s/assets/images/presplash.png
icon.filename = %(source.dir)s/assets/icons/icon.png

# Build options
p4a.branch = develop
p4a.options = --debug
android.private_storage = true
android.accept_sdk_license = true
android.enable_androidx = true

# Add these for better performance
android.add_compiles = 
    androidx.appcompat:appcompat:1.3.0,
    androidx.core:core:1.6.0,
    androidx.multidex:multidex:2.0.1

# Add these for camera and media
android.add_packages = 
    androidx.camera:camera-core:1.1.0,
    androidx.camera:camera-camera2:1.1.0,
    androidx.camera:camera-lifecycle:1.1.0,
    androidx.camera:camera-view:1.1.0

[buildozer]
log_level = 2
warn_on_root = 1

# Presplash (create a simple one)
[app::presplash]
color = 000000

# Icon (create different sizes)
[app::icon]
0 = assets/icons/icon.png
