
#include <ESP8266WiFi.h>
#include <ESP8266HTTPClient.h>
#include <SPI.h>
#include <MFRC522.h>

// =========================
// KONFIGURASI RFID
// =========================

#define SS_PIN D8
#define RST_PIN D2

MFRC522 rfid(SS_PIN, RST_PIN);

// =========================
// KONFIGURASI WIFI
// =========================

const char* ssid = "NAMA_WIFI_KAMU";
const char* password = "PASSWORD_WIFI_KAMU";

// =========================
// ALAMAT SERVER FLASK
// =========================

const char* serverUrl = "http://192.168.1.46:5000/rfid";

// =========================
// SETUP
// =========================

void setup() {

  Serial.begin(9600);

  SPI.begin();
  rfid.PCD_Init();

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  delay(1000);

  Serial.println();
  Serial.println("================================");
  Serial.println("   RFID E-MONEY PARKING SYSTEM");
  Serial.println("================================");

  Serial.println("\nMencoba koneksi WiFi...");

  WiFi.begin(ssid, password);

  int percobaan = 0;

  while (WiFi.status() != WL_CONNECTED && percobaan < 30) {

    delay(500);
    Serial.print(".");

    percobaan++;
  }

  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {

    Serial.println("WiFi terhubung!");

    Serial.print("IP ESP8266: ");
    Serial.println(WiFi.localIP());

    Serial.print("Gateway: ");
    Serial.println(WiFi.gatewayIP());

    Serial.print("Subnet: ");
    Serial.println(WiFi.subnetMask());

    Serial.print("Sinyal WiFi: ");
    Serial.println(WiFi.RSSI());

  } else {

    Serial.println("GAGAL TERHUBUNG KE WIFI!");

    Serial.print("Kode status: ");
    Serial.println(WiFi.status());

  }

  Serial.println("\nRFID siap digunakan!");
}

// =========================
// LOOP UTAMA
// =========================

void loop() {

  static String lastUID = "";
  static unsigned long lastScanTime = 0;

  // Memeriksa keberadaan kartu
  if (!rfid.PICC_IsNewCardPresent()) {
    return;
  }

  // Membaca UID kartu
  if (!rfid.PICC_ReadCardSerial()) {
    return;
  }

  String uid = "";

  for (byte i = 0; i < rfid.uid.size; i++) {

    if (rfid.uid.uidByte[i] < 0x10) {
      uid += "0";
    }

    uid += String(rfid.uid.uidByte[i], HEX);

    if (i < rfid.uid.size - 1) {
      uid += " ";
    }
  }

  uid.toUpperCase();

  unsigned long currentTime = millis();

  // =========================
  // PENCEGAHAN TAP GANDA
  // =========================

  if (uid == lastUID &&
      currentTime - lastScanTime < 3000) {

    Serial.println("\nTap ganda terdeteksi!");
    Serial.println("Transaksi diabaikan.");

    rfid.PICC_HaltA();
    rfid.PCD_StopCrypto1();

    return;
  }

  lastUID = uid;
  lastScanTime = currentTime;

  Serial.println("\n================================");
  Serial.println("KARTU TERDETEKSI!");
  Serial.println("================================");

  Serial.print("UID: ");
  Serial.println(uid);

  // =========================
  // MEMERIKSA WIFI
  // =========================

  Serial.println("\n=== KONEKSI KE SERVER ===");

  Serial.print("Status WiFi: ");
  Serial.println(WiFi.status());

  Serial.print("IP ESP8266: ");
  Serial.println(WiFi.localIP());

  Serial.print("Sinyal WiFi: ");
  Serial.println(WiFi.RSSI());

  // Mencoba menghubungkan ulang jika WiFi terputus
  if (WiFi.status() != WL_CONNECTED) {

    Serial.println("WiFi terputus!");
    Serial.println("Mencoba menghubungkan ulang...");

    WiFi.reconnect();

    unsigned long mulai = millis();

    while (WiFi.status() != WL_CONNECTED &&
           millis() - mulai < 10000) {

      delay(500);
      Serial.print(".");
    }

    Serial.println();
  }

  // =========================
  // MENGIRIM UID KE FLASK
  // =========================

  if (WiFi.status() == WL_CONNECTED) {

    WiFiClient client;
    HTTPClient http;

    http.setTimeout(5000);
    http.setReuse(false);

    Serial.println("Membuka koneksi HTTP...");

    if (http.begin(client, serverUrl)) {

      http.addHeader("Content-Type", "application/json");

      String payload = "{\"uid\":\"" + uid + "\"}";

      Serial.println("Mengirim data ke Flask...");
      Serial.println("Payload: " + payload);

      int httpCode = http.POST(payload);

      Serial.print("HTTP Response: ");
      Serial.println(httpCode);

      // Jika mendapatkan respons dari server
      if (httpCode > 0) {

        Serial.println("\nBalasan server:");

        String response = http.getString();

        Serial.println(response);

        Serial.println("\nPengiriman data berhasil!");

      } else {

        Serial.println("\nGagal menghubungi server!");

        Serial.print("Detail error: ");
        Serial.println(http.errorToString(httpCode));

      }

      http.end();
      client.stop();

    } else {

      Serial.println("Gagal memulai koneksi HTTP!");

    }

  } else {

    Serial.println("WiFi tetap terputus!");
    Serial.println("Data tidak terkirim ke server.");

  }

  // =========================
  // MENYELESAIKAN PEMBACAAN RFID
  // =========================

  rfid.PICC_HaltA();
  rfid.PCD_StopCrypto1();

  delay(1000);
}
