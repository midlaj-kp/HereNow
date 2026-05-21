#include <WiFi.h>
#include <ArduinoWebsockets.h>
#include <BLEDevice.h>
#include <BLEUtils.h>
#include <BLEServer.h>
#include <BLE2902.h>

/**
 * ESP32-S3 Firmware for Duty Leave System
 * Location: Room 33-110
 * 
 * This module connects to the backend via WebSockets, receives dynamic 
 * attendance codes, and broadcasts them via BLE (Bluetooth Low Energy)
 * so students can verify their presence in the room.
 */

// ================= WIFI SETTINGS =================
const char* ssid = "YOUR_WIFI_SSID";         // <--- Change this
const char* password = "YOUR_WIFI_PASSWORD"; // <--- Change this

// ================= SERVER SETTINGS =================
// Use the IP address of your computer running the FastAPI backend
const char* ws_host = "192.168.1.10";        // <--- Change this to your Server IP
const uint16_t ws_port = 8000;
const char* room_id = "33-110";

// ================= GLOBAL OBJECTS =================
using namespace websockets;
WebsocketsClient client;
BLEAdvertising *pAdvertising;
String currentCode = "000000";

// ================= BLE FUNCTIONS =================

void setupBLE() {
    BLEDevice::init("DL_NODE_33-110");
    pAdvertising = BLEDevice::getAdvertising();
    
    // System UUID for device discovery
    pAdvertising->addServiceUUID("4fafc201-1fb5-459e-8fcc-c5c9c331914b");
    pAdvertising->setScanResponse(true);
    
    // Power optimization for S3
    pAdvertising->setMinPreferred(0x06);
    pAdvertising->setMinPreferred(0x12);
    
    BLEDevice::startAdvertising();
    Serial.println("[BLE] Advertising initialized");
}

void updateBLECode(String code) {
    if (code == currentCode) return;
    currentCode = code;
    
    Serial.print("[BLE] Updating broadcast code to: ");
    Serial.println(code);

    pAdvertising->stop();

    BLEAdvertisementData oAdvertisementData = BLEAdvertisementData();
    oAdvertisementData.setFlags(0x04); // BR_EDR_NOT_SUPPORTED
    
    // Format: DL_<ROOM>_<code>
    // This allows the mobile app to identify the room and code in one scan
    String deviceName = "DL_" + String(room_id) + "_" + code;
    oAdvertisementData.setName(deviceName.c_str());
    
    pAdvertising->setAdvertisementData(oAdvertisementData);
    pAdvertising->start();
    Serial.println("[BLE] New advertisement started: " + deviceName);
}

// ================= WEBSOCKET CALLBACKS =================

void onMessageCallback(WebsocketsMessage message) {
    String data = message.data();
    // The server broadcasts the 6-character code
    if (data.length() == 6) {
        updateBLECode(data);
    } else {
        Serial.println("[WS] Received non-code message: " + data);
    }
}

void onEventsCallback(WebsocketsEvent event, String data) {
    if(event == WebsocketsEvent::ConnectionOpened) {
        Serial.println("[WS] Connection Established");
    } else if(event == WebsocketsEvent::ConnectionClosed) {
        Serial.println("[WS] Connection Lost");
    }
}

void connectToWS() {
    String ws_url = "ws://" + String(ws_host) + ":" + String(ws_port) + "/ws/room/" + String(room_id);
    Serial.println("[WS] Connecting to: " + ws_url);
    
    if(client.connect(ws_url)) {
        client.send("READY_ROOM_33-110");
    } else {
        Serial.println("[WS] Connection Failed");
    }
}

// ================= CORE FUNCTIONS =================

void setup() {
    Serial.begin(115200);
    delay(2000);

    Serial.println("\n====================================");
    Serial.println("  DL SYSTEM - ESP32-S3 ROOM NODE  ");
    Serial.println("  LOCATION: Room 33-110           ");
    Serial.println("====================================\n");

    // 1. WiFi Connection
    WiFi.begin(ssid, password);
    Serial.print("[WIFI] Connecting");
    while (WiFi.status() != WL_CONNECTED) {
        delay(500);
        Serial.print(".");
    }
    Serial.println("\n[WIFI] Connected! IP: " + WiFi.localIP().toString());

    // 2. Initialize Hardware Services
    setupBLE();

    // 3. Setup WebSocket
    client.onMessage(onMessageCallback);
    client.onEvent(onEventsCallback);
    connectToWS();
}

void loop() {
    // Keep WebSocket alive and process incoming messages
    if(client.available()) {
        client.poll();
    } else {
        // Automatic Reconnection
        static unsigned long lastAttempt = 0;
        if (millis() - lastAttempt > 5000) {
            lastAttempt = millis();
            connectToWS();
        }
    }

    // Heartbeat to prevent server timeout (every 15s)
    static unsigned long lastHeartbeat = 0;
    if (millis() - lastHeartbeat > 15000) {
        lastHeartbeat = millis();
        if(client.available()) {
            client.send("hb");
        }
    }
}
