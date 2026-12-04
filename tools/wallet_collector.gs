/**
 * Nhận địa chỉ ví công khai từ docs/gui-dia-chi-vi.html và ghi vào Google Sheets.
 *
 * Cài đặt (5 phút):
 * 1. Tạo một Google Sheet mới. Mở Extensions > Apps Script, dán toàn bộ file này.
 * 2. Deploy > New deployment > loại "Web app".
 *    - Execute as: Me
 *    - Who has access: Anyone
 * 3. Sao chép URL Web App (dạng https://script.google.com/macros/s/.../exec).
 * 4. Dán URL đó vào biến ENDPOINT trong docs/gui-dia-chi-vi.html, commit và push.
 *
 * Chỉ lưu: thời điểm + địa chỉ ví công khai. Từ chối mọi thứ không phải địa chỉ Solana
 * (seed phrase, private key, chuỗi dài) và bỏ qua địa chỉ trùng.
 */
var SHEET_NAME = "wallets";
var B58 = /^[1-9A-HJ-NP-Za-km-z]{32,44}$/;

function doPost(e) {
  try {
    var body = JSON.parse((e && e.postData && e.postData.contents) || "{}");
    var addr = String(body.address || "").trim();
    if (body.consent !== true || !B58.test(addr)) return out_("rejected");

    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sh = ss.getSheetByName(SHEET_NAME) || ss.insertSheet(SHEET_NAME);
    if (sh.getLastRow() === 0) sh.appendRow(["received_at", "address"]);

    var last = sh.getLastRow();
    if (last > 1) {
      var existing = sh.getRange(2, 2, last - 1, 1).getValues();
      for (var i = 0; i < existing.length; i++) {
        if (existing[i][0] === addr) return out_("duplicate");
      }
    }
    sh.appendRow([new Date(), addr]);
    return out_("ok");
  } catch (err) {
    return out_("error");
  }
}

function out_(s) {
  return ContentService.createTextOutput(s);
}
