// Display logic: drawing primitives, fonts, screen selection, button
// debouncing, and the four screens.
//
// Set the environment variable AQM_UI_OUT to a folder to also get every
// screen as a BMP picture (what the panel would show), e.g. for
//   python scripts/make_ui_preview.py <folder>

#include <math.h>
#include <stdio.h>
#include <stdlib.h>

#include <string>

#include <unity.h>

#include "indexed_canvas.h"
#include "push_button.h"
#include "ui_controller.h"
#include "ui_pages.h"

namespace {

IndexedCanvas canvas;

UiSnapshot typicalNight() {
  UiSnapshot s = {};
  s.co2Ppm = 842.0f;
  s.co2Level = AlertLevel::Normal;
  s.co2ForecastPpm = 965.0f;
  s.forecastMinutes = 15;
  s.warningActive = false;
  s.warningLimitPpm = 1000.0f;
  s.temperatureC = 27.4f;
  s.humidityPct = 63.0f;
  s.pm25UgM3 = 12.0f;
  s.tvocPpb = 180.0f;
  s.vocLevel = AlertLevel::Normal;
  s.fanFraction = 0.0f;
  s.fanRpm = 0;
  s.wifiUp = true;
  s.linkUp = true;
  s.pendingRecords = 0;
  s.uptimeS = 3 * 3600 + 12 * 60;
  return s;
}

int countColor(uint8_t color) {
  int count = 0;
  for (int y = 0; y < IndexedCanvas::kSize; ++y) {
    for (int x = 0; x < IndexedCanvas::kSize; ++x) {
      if (canvas.pixel(x, y) == color) {
        ++count;
      }
    }
  }
  return count;
}

void saveBmp(const char* name) {
  const char* folder = getenv("AQM_UI_OUT");
  if (folder == nullptr || folder[0] == '\0') {
    return;
  }
  const std::string path = std::string(folder) + "/" + name + ".bmp";
  FILE* file = fopen(path.c_str(), "wb");
  if (file == nullptr) {
    return;
  }
  const int n = IndexedCanvas::kSize;
  const uint32_t dataBytes = static_cast<uint32_t>(n) * n * 3;
  const uint32_t fileBytes = 54 + dataBytes;
  uint8_t header[54] = {'B', 'M'};
  header[2] = static_cast<uint8_t>(fileBytes);
  header[3] = static_cast<uint8_t>(fileBytes >> 8);
  header[4] = static_cast<uint8_t>(fileBytes >> 16);
  header[10] = 54;
  header[14] = 40;
  header[18] = static_cast<uint8_t>(n);
  header[22] = static_cast<uint8_t>(n);
  header[26] = 1;
  header[28] = 24;
  fwrite(header, 1, sizeof(header), file);
  uint16_t row[IndexedCanvas::kSize];
  for (int y = n - 1; y >= 0; --y) {
    canvas.rowToRgb565(y, kUiPalette, row);
    for (int x = 0; x < n; ++x) {
      const uint16_t c = row[x];
      const uint8_t bgr[3] = {static_cast<uint8_t>((c & 0x1F) << 3),
                              static_cast<uint8_t>(((c >> 5) & 0x3F) << 2),
                              static_cast<uint8_t>((c >> 11) << 3)};
      fwrite(bgr, 1, 3, file);
    }
  }
  fclose(file);
}

// --- canvas ------------------------------------------------------------------

void test_pixels_keep_their_colour_and_neighbours() {
  canvas.clear(0);
  canvas.setPixel(10, 20, 7);
  canvas.setPixel(11, 20, 3);
  TEST_ASSERT_EQUAL_UINT8(7, canvas.pixel(10, 20));
  TEST_ASSERT_EQUAL_UINT8(3, canvas.pixel(11, 20));
  TEST_ASSERT_EQUAL_UINT8(0, canvas.pixel(12, 20));
  canvas.setPixel(-1, 5, 9);
  canvas.setPixel(240, 5, 9);
  TEST_ASSERT_EQUAL(0, countColor(9));
}

void test_fill_rect_covers_exactly_its_area() {
  canvas.clear(0);
  canvas.fillRect(5, 7, 10, 4, 2);
  TEST_ASSERT_EQUAL(40, countColor(2));
  TEST_ASSERT_EQUAL_UINT8(2, canvas.pixel(14, 10));
  TEST_ASSERT_EQUAL_UINT8(0, canvas.pixel(15, 10));
}

void test_ring_quarter_lies_between_its_angles() {
  canvas.clear(0);
  // From twelve to three o'clock.
  canvas.fillRing(120, 120, 80, 100, 0.0f, 90.0f, 5);
  TEST_ASSERT_EQUAL_UINT8(5, canvas.pixel(120 + 64, 120 - 64));   // 45 degrees, radius 90
  TEST_ASSERT_EQUAL_UINT8(0, canvas.pixel(120 + 64, 120 + 64));   // 135 degrees
  TEST_ASSERT_EQUAL_UINT8(0, canvas.pixel(120 - 64, 120 - 64));   // 315 degrees
  TEST_ASSERT_EQUAL_UINT8(0, canvas.pixel(120 + 35, 120 - 35));   // radius 50: inside the hole
}

void test_ring_wider_than_half_a_turn_leaves_only_the_gap() {
  canvas.clear(0);
  canvas.fillRing(120, 120, 80, 100, -135.0f, 135.0f, 5);
  TEST_ASSERT_EQUAL_UINT8(5, canvas.pixel(120, 120 - 90));        // top
  TEST_ASSERT_EQUAL_UINT8(5, canvas.pixel(120 - 90, 120));        // left
  TEST_ASSERT_EQUAL_UINT8(5, canvas.pixel(120 + 90, 120));        // right
  TEST_ASSERT_EQUAL_UINT8(0, canvas.pixel(120, 120 + 90));        // bottom: the gap
}

void test_empty_ring_draws_nothing() {
  canvas.clear(0);
  canvas.fillRing(120, 120, 80, 100, -135.0f, -135.0f, 5);
  TEST_ASSERT_EQUAL(0, countColor(5));
}

void test_text_width_is_the_sum_of_advances() {
  const int one = IndexedCanvas::textWidth(kUiFontHuge, "8");
  TEST_ASSERT_GREATER_THAN(20, one);
  TEST_ASSERT_EQUAL(4 * one, IndexedCanvas::textWidth(kUiFontHuge, "8888"));
  TEST_ASSERT_EQUAL(0, IndexedCanvas::textWidth(kUiFontHuge, ""));
}

void test_text_draws_inside_its_box() {
  canvas.clear(0);
  const int end = canvas.drawText(60, 150, kUiFontHuge, "8", 1);
  TEST_ASSERT_GREATER_THAN(200, countColor(1));
  for (int y = 0; y < IndexedCanvas::kSize; ++y) {
    for (int x = 0; x < IndexedCanvas::kSize; ++x) {
      if (canvas.pixel(x, y) == 1) {
        TEST_ASSERT_TRUE(x >= 60 && x < end);
        TEST_ASSERT_TRUE(y > 150 - kUiFontHuge.digitHeight - 2 && y <= 151);
      }
    }
  }
}

void test_vietnamese_letters_are_in_the_small_font() {
  const char* text = "Nhiệt độ ẩm bụi mịn hữu cơ chờ dự báo µg/m³ °C";
  const char* cursor = text;
  int letters = 0;
  for (uint16_t code = nextCodePoint(cursor); code != 0; code = nextCodePoint(cursor)) {
    TEST_ASSERT_NOT_NULL_MESSAGE(findGlyph(kUiFontSmall, code), "glyph missing");
    ++letters;
  }
  TEST_ASSERT_EQUAL(46, letters);
}

void test_utf8_decoding() {
  const char* text = "a\xC2\xB0\xE1\xBB\x87";   // a, degree sign, e with circumflex and dot below
  TEST_ASSERT_EQUAL_UINT16('a', nextCodePoint(text));
  TEST_ASSERT_EQUAL_UINT16(0x00B0, nextCodePoint(text));
  TEST_ASSERT_EQUAL_UINT16(0x1EC7, nextCodePoint(text));
  TEST_ASSERT_EQUAL_UINT16(0, nextCodePoint(text));
}

// --- button --------------------------------------------------------------------

void test_button_reports_one_press_after_the_debounce_time() {
  PushButton button(30);
  TEST_ASSERT_FALSE(button.update(true, 0));
  TEST_ASSERT_FALSE(button.update(true, 20));
  TEST_ASSERT_TRUE(button.update(true, 31));
  TEST_ASSERT_FALSE(button.update(true, 60));
  TEST_ASSERT_FALSE(button.update(false, 100));
  TEST_ASSERT_FALSE(button.update(false, 140));
  TEST_ASSERT_FALSE(button.isPressed());
}

void test_button_ignores_contact_bounce() {
  PushButton button(30);
  uint32_t t = 0;
  for (int i = 0; i < 10; ++i) {
    TEST_ASSERT_FALSE(button.update(i % 2 == 0, t));
    t += 5;
  }
  TEST_ASSERT_FALSE(button.isPressed());
}

// --- screen selection ------------------------------------------------------------

void test_pages_cycle_and_return_home_after_the_timeout() {
  UiController ui(30000, 500);
  TEST_ASSERT_TRUE(ui.page() == UiPage::Co2);
  ui.nextPage(1000);
  TEST_ASSERT_TRUE(ui.page() == UiPage::Climate);
  ui.nextPage(2000);
  ui.nextPage(3000);
  TEST_ASSERT_TRUE(ui.page() == UiPage::System);
  ui.nextPage(4000);
  TEST_ASSERT_TRUE(ui.page() == UiPage::Co2);

  ui.nextPage(5000);
  ui.tick(34000);
  TEST_ASSERT_TRUE(ui.page() == UiPage::Climate);
  ui.tick(35000);
  TEST_ASSERT_TRUE(ui.page() == UiPage::Co2);
}

void test_rising_to_warning_brings_the_co2_screen_back() {
  UiController ui;
  UiSnapshot s = typicalNight();
  ui.onSnapshot(s);
  ui.nextPage(100);
  s.co2Level = AlertLevel::Notice;
  ui.onSnapshot(s);
  TEST_ASSERT_TRUE(ui.page() == UiPage::Climate);
  s.co2Level = AlertLevel::Warning;
  ui.onSnapshot(s);
  TEST_ASSERT_TRUE(ui.page() == UiPage::Co2);
  // Staying at the same level does not take the screen away again.
  ui.nextPage(200);
  ui.onSnapshot(s);
  TEST_ASSERT_TRUE(ui.page() == UiPage::Climate);
}

void test_redraw_is_requested_only_when_something_changed() {
  UiController ui(30000, 500);
  TEST_ASSERT_TRUE(ui.tick(0));      // first screen
  TEST_ASSERT_FALSE(ui.tick(100));
  TEST_ASSERT_TRUE(ui.tick(500));    // blink phase on the CO2 screen
  ui.nextPage(600);
  TEST_ASSERT_TRUE(ui.tick(610));
  TEST_ASSERT_FALSE(ui.tick(1100));  // no blinking parts on the other screens
  ui.onSnapshot(typicalNight());
  TEST_ASSERT_TRUE(ui.tick(1200));
}

// --- screens ---------------------------------------------------------------------

void test_gauge_scale() {
  TEST_ASSERT_EQUAL_FLOAT(0.0f, co2GaugeFraction(300.0f));
  TEST_ASSERT_EQUAL_FLOAT(0.5f, co2GaugeFraction(1200.0f));
  TEST_ASSERT_EQUAL_FLOAT(1.0f, co2GaugeFraction(5000.0f));
  TEST_ASSERT_EQUAL_FLOAT(0.0f, co2GaugeFraction(NAN));
}

void test_co2_screen_uses_the_level_colour() {
  UiSnapshot s = typicalNight();
  renderPage(canvas, UiPage::Co2, s, true);
  saveBmp("1_co2_binh_thuong");
  const int green = countColor(uicolor::kNormal);
  TEST_ASSERT_GREATER_THAN(1000, green);
  TEST_ASSERT_EQUAL(0, countColor(uicolor::kCritical));

  s.co2Ppm = 1180.0f;
  s.co2Level = AlertLevel::Notice;
  s.co2ForecastPpm = 1420.0f;
  s.warningActive = true;
  s.warningLimitPpm = 1500.0f;
  s.minutesToLimit = 19;
  renderPage(canvas, UiPage::Co2, s, true);
  saveBmp("2_co2_canh_bao_som");
  TEST_ASSERT_GREATER_THAN(1000, countColor(uicolor::kNotice));
  TEST_ASSERT_GREATER_THAN(50, countColor(uicolor::kWarning));   // the early-warning line
  renderPage(canvas, UiPage::Co2, s, false);
  TEST_ASSERT_EQUAL(0, countColor(uicolor::kWarning));           // hidden in the other blink phase
}

int countColorInRows(uint8_t color, int firstRow, int lastRow) {
  int count = 0;
  for (int y = firstRow; y <= lastRow; ++y) {
    for (int x = 0; x < IndexedCanvas::kSize; ++x) {
      if (canvas.pixel(x, y) == color) {
        ++count;
      }
    }
  }
  return count;
}

void test_co2_screen_shows_the_time_to_the_next_limit() {
  UiSnapshot s = typicalNight();
  renderPage(canvas, UiPage::Co2, s, true);
  const int without = countColorInRows(uicolor::kLabel, 186, 206);

  s.etaMinutes = 110;
  s.etaLimitPpm = 1000.0f;
  renderPage(canvas, UiPage::Co2, s, true);
  saveBmp("8_co2_thoi_gian_toi_nguong");
  const int with = countColorInRows(uicolor::kLabel, 186, 206);
  TEST_ASSERT_GREATER_THAN(without + 50, with);
  // Steady, not blinking.
  renderPage(canvas, UiPage::Co2, s, false);
  TEST_ASSERT_EQUAL(with, countColorInRows(uicolor::kLabel, 186, 206));

  // An active early warning takes the line over.
  s.warningActive = true;
  s.minutesToLimit = 19;
  renderPage(canvas, UiPage::Co2, s, false);
  TEST_ASSERT_EQUAL(without, countColorInRows(uicolor::kLabel, 186, 206));
}

void test_co2_ring_flashes_at_warning_level() {
  UiSnapshot s = typicalNight();
  s.co2Ppm = 1720.0f;
  s.co2Level = AlertLevel::Warning;
  s.co2ForecastPpm = 1790.0f;
  renderPage(canvas, UiPage::Co2, s, true);
  saveBmp("3_co2_muc_canh_bao");
  const int lit = countColor(uicolor::kWarning);
  renderPage(canvas, UiPage::Co2, s, false);
  const int dark = countColor(uicolor::kWarning);
  TEST_ASSERT_GREATER_THAN(dark + 3000, lit);
  TEST_ASSERT_GREATER_THAN(500, dark);   // the number stays on
}

void test_missing_values_are_drawn_as_dashes() {
  UiSnapshot s = typicalNight();
  s.co2Ppm = NAN;
  s.co2ForecastPpm = NAN;
  s.temperatureC = NAN;
  s.humidityPct = NAN;
  s.pm25UgM3 = NAN;
  s.tvocPpb = NAN;
  s.linkUp = false;
  s.wifiUp = false;
  renderPage(canvas, UiPage::Co2, s, true);
  saveBmp("7_co2_khong_co_cam_bien");
  // No ring segment, only the dashes.
  TEST_ASSERT_LESS_THAN(1500, countColor(uicolor::kNormal));
  TEST_ASSERT_GREATER_THAN(100, countColor(uicolor::kNormal));
  renderPage(canvas, UiPage::Air, s, true);
  TEST_ASSERT_GREATER_THAN(20, countColor(uicolor::kText));
}

void test_secondary_screens_draw_inside_the_round_panel() {
  UiSnapshot s = typicalNight();
  s.tvocPpb = 1650.0f;
  s.vocLevel = AlertLevel::Warning;
  s.fanFraction = 0.45f;
  s.fanRpm = 1180;
  s.purifierOn = true;
  s.pendingRecords = 37;
  s.linkUp = false;
  const UiPage pages[] = {UiPage::Climate, UiPage::Air, UiPage::System};
  const char* names[] = {"4_nhiet_am", "5_bui_voc", "6_he_thong"};
  for (int i = 0; i < 3; ++i) {
    renderPage(canvas, pages[i], s, true);
    saveBmp(names[i]);
    int textPixels = 0;
    for (int y = 0; y < IndexedCanvas::kSize; ++y) {
      for (int x = 0; x < IndexedCanvas::kSize; ++x) {
        const uint8_t c = canvas.pixel(x, y);
        if (c == uicolor::kBackground) {
          continue;
        }
        const int dx = x - 120;
        const int dy = y - 120;
        TEST_ASSERT_TRUE_MESSAGE(dx * dx + dy * dy <= 119 * 119, "drawn outside the round panel");
        if (c != uicolor::kTrack) {
          ++textPixels;
        }
      }
    }
    TEST_ASSERT_GREATER_THAN(300, textPixels);
  }
  renderPage(canvas, UiPage::Air, s, true);
  TEST_ASSERT_GREATER_THAN(100, countColor(uicolor::kWarning));   // TVOC value in its level colour
}

}  // namespace

void setUp() {}
void tearDown() {}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_pixels_keep_their_colour_and_neighbours);
  RUN_TEST(test_fill_rect_covers_exactly_its_area);
  RUN_TEST(test_ring_quarter_lies_between_its_angles);
  RUN_TEST(test_ring_wider_than_half_a_turn_leaves_only_the_gap);
  RUN_TEST(test_empty_ring_draws_nothing);
  RUN_TEST(test_text_width_is_the_sum_of_advances);
  RUN_TEST(test_text_draws_inside_its_box);
  RUN_TEST(test_vietnamese_letters_are_in_the_small_font);
  RUN_TEST(test_utf8_decoding);
  RUN_TEST(test_button_reports_one_press_after_the_debounce_time);
  RUN_TEST(test_button_ignores_contact_bounce);
  RUN_TEST(test_pages_cycle_and_return_home_after_the_timeout);
  RUN_TEST(test_rising_to_warning_brings_the_co2_screen_back);
  RUN_TEST(test_redraw_is_requested_only_when_something_changed);
  RUN_TEST(test_gauge_scale);
  RUN_TEST(test_co2_screen_uses_the_level_colour);
  RUN_TEST(test_co2_screen_shows_the_time_to_the_next_limit);
  RUN_TEST(test_co2_ring_flashes_at_warning_level);
  RUN_TEST(test_missing_values_are_drawn_as_dashes);
  RUN_TEST(test_secondary_screens_draw_inside_the_round_panel);
  return UNITY_END();
}
