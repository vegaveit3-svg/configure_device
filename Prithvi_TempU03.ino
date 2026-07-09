// Paste your complete code here and save the file.
/*
 * Prithvi_TempU03.ino  v30 — PRITHVI EDITION
 * Hardware : ESP32-C3 Mini + 1.3" 128x64 I2C OLED (SH1106) + SHT4x +
 *            2x MAX31865 + Buzzer GPIO1
 *
 * KEY FEATURE: Wall-clock anchor sleep — records land on exact boundaries.
 *   Every record timestamp is always exactly interval seconds apart.
 *   WiFi send overhead is absorbed into sleep, never into timestamp gaps.
 *
 * ALL FIXES:
 *  F1  Cold boot restores rtcNextRecordId from last record in file
 *  F2  Cold boot restores rtcRecordCount from actual file size
 *  F3  Cold boot restores rtcTimeSynced from flash
 *  F4  syncNTPTime() sets ESP32 RTC, ticks during deep sleep
 *  F5  syncNTPTime() persists synced flag to flash
 *  F6  mqttCallback() ok:false exits immediately, no 30s hang
 *  F7  goToDeepSleep() removed broken esp_sleep_disable_wakeup_source
 *  F8  runConfigMode() idle timeout sleeps only, never auto-starts logging
 *  F9  syncNTPTime() silent param - display stays OFF during auto-sync
 *  F10 doSensorReading() checks f.write() return, rolls back on failure
 *  F11 Sensor read before WiFi send
 *  F12 ACK stale check - publishOk=false if ack_id did not increase
 *  F13 PLAN B - getCurrentAbsoluteTime() = time(NULL) from ESP32 RTC
 *      initDisplay() forces display off on boot so W/- shows correctly
 *  F14 syncNTPTime() first sync configTime(), re-syncs use settimeofday()
 *  F15 PRECISION TIMING - wall-clock anchor sleep, exact interval gaps
 *  F16 TWO-PHASE WAKE - WiFi send runs between log boundaries, never on them
 *      Phase 1 (log wake): read sensor, if WiFi due sleep partial interval
 *      Phase 2 (WiFi wake): send data only, sleep until next log boundary
 *      Result: even when interval == wifi_interval, zero logs are missed
 *      Requires interval >= WIFI_HEADSTART_SEC (100s) for two-phase path
 *      Intervals < 100s fall back to single-phase (WiFi after sensor read)
 *  F17 PERSISTENT RECORD_ID - counter never resets, survives CLEAR_DATA
 *      CLEAR_ACK preserves rtcNextRecordId (only resets ACK tracking)
 *      clearData() saves counter to flash before removing file
 *      Cold boot priority: file > flash saved > fallback
 *      Prevents record_id collision across 10,000+ device deployments
 *  F18 RTC RESET DETECTION - validates time(NULL) > 1750000000 on cold boot
 *      ESP32 RTC is NOT battery-backed — power cut resets it to 0
 *      flashSynced=true alone is not enough to trust time(NULL)
 *      If RTC reset detected: apply compile time fallback + force NTP resync
 *      Prevents timestamps jumping back to compile time after power cycle
 *  F19 IMMEDIATE NTP ON COLD BOOT - syncs time in setup() not startLogging()
 *      After power cycle, NTP attempted immediately before config/logging mode
 *      Ensures correct time is set before any records are written
 *      Works in both online and offline mode (offline: compile time fallback)
 *  F20 NTP AFTER ACK - after successful publish+ACK, NTP re-synced before
 *      WiFi disconnect. Ensures L: timestamp on display reflects true IST
 *      immediately after upload, not compile-time or drifted RTC time.
 *  F21 UI REFRESH - display labels updated for Prithvi product identity:
 *      "PRITHVI" header, T1/T2 channel labels, "INT" internal sensor,
 *      "PRITHVI Config" screen, record count replaces RTD on/off indicators,
 *      "Send to Server" replaces "MQTT" in manual send flow,
 *      A: ACK line removed from data screen, smaller play/pause icon,
 *      battery bar shown without % symbol.
 *  F22 ASSET INFO EXTENDED - Serial (MAC) and ID (user-configurable) added
 *      to location screen. locId persisted to flash like other location fields.
 *      locId configurable via MQTT location_labels.id field.
 *      Single-page layout: Loc/Hub/Area/CFA/SN all on one screen.
 *  F23 SCREEN WRAP FIX - 3 screens cycle cleanly 0->1->2->0.
 *      locationSubPage removed (single-page location screen only).
 *      Default intervals corrected: both interval and wifi_interval = 60s.
 *  F24 RTD ALARM + BUZZER - GPIO1 buzzer sounds 3 short beeps when any RTD
 *      reading crosses its configured high or low limit.
 *      New Config fields: t1_low, t1_high, t2_low, t2_high.
 *      Configurable via MQTT: t1_low, t1_high, t2_low, t2_high.
 *      rtcAlarmFlags (RTC memory) persists alarm state across sleep cycles:
 *        bit 0 = T1 LOW,  bit 1 = T1 HIGH
 *        bit 2 = T2 LOW,  bit 3 = T2 HIGH
 *      Buzzer always forced OFF before deep sleep — prevents battery drain.
 *      Asset Info screen shows active alarm instead of SN when alarm active.
 *      CONFIG_VER bumped to 4 — old flash config auto-resets to safe defaults.
 *  F25 CONFIGURABLE ALARM DURATION + COUNT LIMIT
 *      New Config fields: alarm_buzz_sec, alarm_max_count.
 *      buzzAlarmDuration() runs repeating ON/OFF pattern for alarm_buzz_sec seconds.
 *      rtcAlarmBuzzCount tracks events per excursion, resets when sensor clears.
 *      CONFIG_VER bumped to 5.
 *  F26 TIMEZONE FIX — IST-5:30 + GMT_OFFSET_SEC=0 (no double offset)
 *  F27 BUZZER VOLUME FIX — LEDC PWM 2700Hz replaces DC HIGH
 *      Direct GPIO HIGH drives buzzer at DC — only ~20% rated volume.
 *      LEDC generates 2700Hz square wave at 50% duty cycle which resonates
 *      the buzzer diaphragm — significantly louder with same hardware.
 *      Works for both active buzzers (internal oscillator) and passive buzzers.
 *  F28 5-SCREEN DISPLAY — two new screens added:
 *      Screen 3 (Alarm Status): T1/T2 configured limits + IN RANGE/HIGH!/LOW!
 *      Screen 4 (Buzzer Config): buzz duration, max count, fired count, alarm state
 *      Screen cycling: 0→1→2→3→4→0 (wraps at 5)
 *  F30 COLD-BOOT TIME SYNC RELIABILITY FIX
 *      ROOT CAUSE of "random" wrong timestamps after a full power off/on:
 *      startLogging() set rtcTimeSynced = true immediately after applying the
 *      compile-time fallback, even when real NTP sync had FAILED. Since the
 *      firmware's compile date is always > 1750000000, this fake "synced"
 *      flag passed every downstream validity check, so the device fully
 *      trusted a clock anchored to whenever it was last flashed — until the
 *      next successful send corrected it (F20). Whether this happened was a
 *      coin flip depending on WiFi conditions in the first few seconds after
 *      power-up, which is exactly why the bad timestamps looked random.
 *      Three changes:
 *        1. startLogging() no longer marks rtcTimeSynced = true on fallback.
 *           The device keeps retrying real NTP on every future WiFi wake
 *           instead of trusting an unverified clock.
 *        2. connectWiFi() now tries saved field credentials FIRST, DEFAULT_SSID
 *           only as a last resort — previously DEFAULT_SSID was tried first on
 *           every boot, burning ~8s that shrank the effective NTP retry window.
 *        3. Both the F19 cold-boot sync and startLogging() now retry NTP up to
 *           3 times with a short backoff instead of giving up after one try,
 *           since WiFi association right after power-up is less reliable than
 *           during a normal wake.
 *      OLED now shows "TIME NOT SYNCED!" on the logging-started screen if the
 *      compile-time fallback had to be used, so it's visible in the field.
 *  F31 TZ-CLOBBER FIX — ESP32's configTime() secretly overwrites the "TZ" env
 *      var using its own gmtOffset/daylightOffset args (internal setTimeZone()
 *      call), replacing "IST-5:30" with "UTC0" on every call — success or not.
 *      This was always latent but rarely visible while NTP sync mostly failed
 *      (pre-F30). Once F30 made sync succeed reliably, configTime() started
 *      firing almost every boot, so nearly every session silently flipped to
 *      displaying/logging UTC instead of IST partway through. Fix: re-apply
 *      setenv("TZ","IST-5:30",1); tzset(); immediately after every configTime()
 *      call inside syncNTPTime(), so the correct TZ is restored right away.
 *      The underlying stored epoch was never wrong — only local-time display
 *      formatting was affected.
 *  F32 BUTTON/DISPLAY FIXES
 *      1. LONG_PRESS_MS changed from 10000 to 7000. Releasing the button at
 *         ~7s previously registered as an ordinary short press (cycles the
 *         screen) instead of triggering enterMqttSendingMode(), since the
 *         long-press check only fires while the button is STILL held down
 *         and 10 full continuous seconds were required.
 *      2. Fixed display staying on indefinitely after a button-wake logging
 *         session times out. The idle-timeout branch in runLoggingSession()'s
 *         button-wake loop called goToDeepSleep() directly without first
 *         calling turnDisplayOff() (unlike the equivalent path in
 *         runConfigMode()), so the Nokia 5110 kept showing its last frame —
 *         and drawing power — for the entire sleep interval until the next
 *         wake event.
 *  F33 AUTO-RESUME LOGGING AFTER UNEXPECTED RESET
 *      rtcLoggingActive lives in RTC memory, which survives deep sleep but
 *      NOT a true reset (brownout during a WiFi transmit burst on a sagging
 *      battery, a loose connection, a firmware fault, etc). Previously any
 *      such reset silently dropped the device into idle config mode with no
 *      visible message — it stayed there indefinitely until a human noticed
 *      and manually triple-pressed to restart logging.
 *      Fix: a "logging_active" flag is now persisted to flash on every
 *      explicit start (startLogging()) and stop (stopLogging()). On cold
 *      boot, if this flag says logging was active, the device shows
 *      "Auto-Resumed / After reset" on the OLED, takes one sensor reading,
 *      and goes back to the normal wall-clock-anchored sleep schedule —
 *      instead of sitting idle. This treats the *symptom* (silent stop); if
 *      auto-resumes are happening often, the underlying cause is worth
 *      investigating on the hardware side — most commonly a battery voltage
 *      sag during WiFi TX current spikes, fixable with a bulk capacitor
 *      across the supply near the ESP32, or a loose/marginal connection.
 *  F34 NTP POLLING FIX — getLocalTime() defaults to blocking up to 5000ms
 *      INTERNALLY per call when time isn't ready yet. Called with no timeout
 *      argument inside syncNTPTime()'s own NTP_TIMEOUT_MS-bounded loop, one
 *      or two calls could eat almost the entire budget by themselves,
 *      leaving barely any real retries — silently working against the F30
 *      retry loop and F31 TZ fix even though both were correct. Fixed by
 *      passing a short internal timeout (250ms) so the outer loop actually
 *      polls many times across the full window. NTP_TIMEOUT_MS also raised
 *      8000 → 12000 for extra margin. Added IP/RSSI logging on WiFi connect
 *      so a future NTP failure can be told apart from a WiFi failure at a
 *      glance in the serial log.
 *  F35 ICON UPDATES — play icon changed from a 3-line hollow outline to a
 *      solid filled triangle (drawTriangle()). WiFi status indicator changed
 *      from a "W"/"-" text character to a small cloud icon — filled cloud
 *      when WiFi/upload is enabled, hollow outline cloud when disabled.
 *  F36 UI CLEANUP — cloud icon (F35) was too large (radius 2-3 discs, 10px
 *      wide) and visually clashed with neighboring status-bar elements,
 *      making the top row look garbled at a glance. Shrunk to a compact
 *      ~7x5px icon matching the visual weight of the text it replaced.
 *      P: (unsent count) text removed from the main data screen per
 *      request — still visible on the Config screen ("Unsent:%lu").
 *  F37 RESET REASON DIAGNOSTICS — added esp_reset_reason() reporting. Every
 *      boot now logs the actual hardware reset cause to Serial (POWERON,
 *      BROWNOUT, PANIC, TASK_WDT, etc.), and the Auto-Resumed OLED message
 *      (F33) now shows a short version of it too. This turns "why did it
 *      reset" from a guess into hard evidence — BROWNOUT specifically means
 *      the supply voltage sagged below the safe threshold, almost always
 *      during a current spike (WiFi TX/connect is the most common cause on
 *      battery-powered ESP32 setups).
 *  F38 RETAINED-CONFIG CRASH FIX — root cause of the "Guru Meditation Error:
 *      Instruction access fault" crashes and the very frequent Auto-Resumed
 *      cycling. A RETAINED MQTT message on data/{id}/config/set (containing
 *      wifi_ssid/wifi_pass) gets redelivered on EVERY subscribe — i.e. every
 *      single MQTT connect. applyConfigFromJson() unconditionally triggered
 *      applyWiFiUpdate() (live WiFi.disconnect()+WiFi.begin()) any time these
 *      fields were present, with no check for whether anything actually
 *      changed. That meant every MQTT session immediately tore down and
 *      rebuilt the WiFi connection mid-flight — racing with the same
 *      connection mqtt.loop()/publishBatch() were actively using — which is
 *      exactly what produced "wifi:sta is connecting, cannot set config"
 *      followed by a crash, every time. Fixed by comparing the incoming
 *      wifi_ssid against connectedSSID (this session's actual live
 *      connection) and skipping the reconnect entirely when it matches.
 *      RECOMMENDED: also clear the retained message server-side —
 *      mosquitto_pub -t 'data/{id}/config/set' -r -n (empty retained
 *      payload), or set retain:false in server.js's config publish — so it
 *      stops being redelivered at all. The firmware fix prevents the crash
 *      either way, but clearing it server-side removes the trigger.
 *  F39 DISPLAY HARDWARE MIGRATION — Nokia 5110 (PCD8544, SPI, 84x48) replaced
 *      with a 1.3" 128x64 I2C OLED (SH1106 controller assumed — this is the
 *      standard chip for 1.3" modules; 0.96" modules are usually SSD1306. If
 *      yours turns out to be SSD1306, swap the single u8g2 constructor line
 *      for U8G2_SSD1306_128X64_NONAME_F_HW_I2C — everything else is
 *      unaffected). New display shares the existing I2C bus with the SHT4x
 *      sensor (SDA=6, SCL=7 — already configured via Wire.begin() in
 *      setup()); different I2C addresses (SH1106 0x3C vs SHT4x 0x44) so no
 *      conflict. PIN_NOKIA_CLK/DIN/CE/DC/RST removed — no longer used, and
 *      GPIO 8/9/10 (previously CE/DC/RST) are now genuinely free. All five
 *      screens (data, config, location, alarm status, buzzer config) redrawn
 *      from scratch for the larger canvas — bigger fonts on the main T1/T2
 *      readings (helvB18 instead of helvB12), more breathing room on every
 *      text screen instead of just scaling the old cramped 84x48 layout into
 *      a corner.
 *  F40 WIFI ICON — replaced the cloud icon with a proper WiFi signal icon
 *      (dot + two radiating arcs, drawn using u8g2's upper-quadrant circle
 *      option). Removed the vertical divider line between T1/T2 per request.
 *  F41 RTD N/A + AUTO-SHRINK FONT
 *      1. isValidRTD() added — any reading outside the physical PT100 range
 *         (-200C to 850C, per IEC 60751) is now treated as invalid/
 *         disconnected and shown as "N/A", instead of a nonsense value like
 *         "-242.0" (which was happening because the MAX31865 fault
 *         thresholds in this firmware are set to 0x0000-0x7FFF, effectively
 *         disabling threshold-based fault detection — an open/disconnected
 *         RTD can compute a wildly implausible temperature without ever
 *         setting the chip's own fault bit). Also applied inside
 *         checkRTDAlarms() so a disconnected sensor can no longer trigger a
 *         false alarm.
 *      2. T1/T2 readings now auto-shrink font (helvB18 -> helvB12) when the
 *         formatted string is too wide to fit — handles 4-digit readings
 *         (e.g. "293.5" from a furnace) and negative readings (e.g. "-99.5")
 *         without clipping or overlapping the other channel.
 *      Removed the INT (SHT4x) line from the Config screen — this board
 *      doesn't have that sensor populated.
 *  F42 THICK WIFI ICON — replaced the thin 1px-outline arcs with proper
 *      thick bands (2px each), matching the standard WiFi symbol look.
 *      Built via filled-disc + erase-cutout (draw a filled upper-half disc,
 *      then punch out a smaller disc in draw-color 0) — this is how you get
 *      a solid ring/arc segment on a monochrome buffer, not a hairline.
 *  F43 BASELINE-ALIGNED DEGREE SYMBOL — the ° C indicator next to each RTD
 *      reading was positioned near the top (cap-height) of the number, like
 *      a superscript. Moved down to sit near the reading's baseline instead,
 *      per request.
 *  F44 SCREEN 0 CLEANUP — both horizontal divider lines (status bar/T1-T2
 *      boundary and T1-T2/footer boundary) removed; zones are now separated
 *      by whitespace only. L: (last log timestamp) footer line removed
 *      entirely. P: (unsent count) remains removed (was already taken out
 *      in F36).
 *  F45 SMALL WIFI ICON VARIANT — drawWifiIcon() gained an optional `small`
 *      parameter (compact 2-arc version) for contexts with limited vertical
 *      room, such as a footer row.
 *  F46 DATA SCREEN MATCHES REFERENCE IMAGE — rebuilt to match a provided
 *      exact reference layout:
 *      1. °C indicator is now a FIXED position per column, next to the
 *         "T1"/"T2" labels — no longer recalculated from the number's
 *         rendered width or attached to its baseline. Simpler and more
 *         robust than the previous width-dependent approach, and matches
 *         the reference image where ° sits by the label, not the digits.
 *      2. Footer changed to a single centered "DD-MMM-YYYY HH:MM" line
 *         (3-letter month name, full 4-digit year, no seconds), e.g.
 *         "04-JUL-2026 19:35" — replacing the earlier removed L: line.
 *      3. WiFi icon stays in the top status bar next to the play/pause
 *         icon (not moved to the footer).
 *      N/A + auto-shrink-font logic (F41) for the readings themselves is
 *      unchanged and still applies.
 *  F47 COMPILE FIX — drawWifiIcon()'s default argument (`bool small = false`)
 *      was accidentally specified in BOTH the prototype and the function
 *      definition. C++ only allows a default argument in one place across
 *      a declaration/definition pair — having it in both is a hard compile
 *      error ("default argument given for parameter 4 ... previous
 *      specification"). Fixed by keeping it only in the prototype.
 *  F48 BOOT LOGO CURTAIN-WIPE — added prithvi_logo_bits[] (128x28 XBM,
 *      dimensions inferred from its 448-byte length — adjust PRITHVI_LOGO_W/H
 *      if it renders wrong on your specific module). showBootLogo() draws
 *      it full-frame every animation frame, then covers it with two black
 *      "curtain" boxes that start meeting at screen-center and shrink
 *      outward frame by frame — so the reveal always starts from the middle
 *      and expands to the edges, like theater curtains opening. Runs at the
 *      very start of startLogging() (triple-press), before the NTP retry
 *      sequence, for immediate feedback. Does NOT run on the F33 auto-resume
 *      path, which stays lightweight since nobody's necessarily watching.
 *  F49 WIFI ICON CLEANUP — reverted from thick filled-disc bands (F42) back
 *      to plain thin outline arcs (3 arcs now instead of 2), which reads
 *      cleaner and less blocky on the actual display. Icon also moved from
 *      top-left (next to play/pause) to top-right (next to battery),
 *      matching the reference layout. Degree-symbol circle next to T1/T2
 *      shrunk from radius 2 to radius 1 per request.
 *  F50 LOGO PLAYS ON EVERY WAKE — moved the showBootLogo() trigger from an
 *      explicit call inside startLogging() to INSIDE turnDisplayOn() itself,
 *      guarded by the existing `if (!displayOn)` check. Since every button-
 *      wake path in the codebase (cold boot into config mode, button-wake
 *      during active logging, manual logging start, auto-resume) already
 *      calls turnDisplayOn() as its first action, the logo now plays on
 *      every genuine off->on transition automatically, everywhere, instead
 *      of only the first manual logging start. No per-call-site changes
 *      needed — this single change covers all of them. Note: this also
 *      means the F33 auto-resume path now shows the ~1.6s logo animation
 *      too, adding a little extra time to that recovery flow.
 *  F51 BIGGER PLAY/PAUSE ICON — play triangle enlarged from 5x6px to 9x11px
 *      per request; pause icon's two bars scaled up to match proportionally
 *      so the two states still look visually consistent.
 *  F52 LIVE-DRAWN "DATA LOGGERS" SUBTITLE — the boot logo's "DATA LOGGERS"
 *      text and its two flanking lines are now drawn as live text/graphics
 *      via code inside showBootLogo(), not baked into the bitmap. The
 *      bitmap's dimensions (PRITHVI_LOGO_W/H) were inferred from byte count
 *      alone and evidently didn't reliably capture that portion — this
 *      guarantees the lines render and makes the text size fully
 *      controllable (bold 7x13 font) instead of locked to bitmap
 *      resolution. Bitmap repositioned near the top (y=4) to leave
 *      dedicated room below for this subtitle row. Logo animation
 *      frequency/duration confirmed unchanged — plays on every off->on
 *      transition per explicit request, ~1.3s each time.
 *  F53 SIGNAL-BAR WIFI ICON — replaced the arc-based WiFi icon with a
 *      cellular-style signal bar indicator (4 bars, increasing height,
 *      bottom-aligned) per request — filled when connected, hollow outline
 *      when disabled.
 *  F54 SIGNAL BARS SHRUNK — heights reduced from {3,5,7,9} to {2,3,5,6} per
 *      request ("thoda chhota").
 *  F55 LOGO REBALANCED — F52 had pinned the bitmap near the top (y=4) to
 *      make room for the "DATA LOGGERS" subtitle, which read as "wrong"
 *      compared to the original centered look. Fixed by treating bitmap +
 *      subtitle as ONE combined block and centering that block vertically
 *      (logoY=6) instead of pinning the bitmap alone to the top — restores
 *      the balanced/centered feel while still leaving clean room for the
 *      subtitle line underneath, no overlap.
 *  F56 REVERTED F52 — the live-drawn "DATA LOGGERS" text + side lines were
 *      an unwanted addition per feedback ("extra likh ke jo aa raha hai wo
 *      nahi chahiye"). Removed entirely. showBootLogo() now shows ONLY the
 *      exact bitmap provided (prithvi_logo_bits), centered vertically, with
 *      the curtain-wipe reveal — nothing drawn by code on top of it.
 *  F57 PCF8563 EXTERNAL RTC — root fix for the underlying problem F18/F30/
 *      F33 were all working around: the ESP32-C3's internal RTC is NOT
 *      battery-backed, so ANY full power loss (not just deep sleep) wipes
 *      it to 0, and the device has no way to know true time until it gets
 *      a fresh NTP fix — which may take a few retries, or fail entirely
 *      offline. A PCF8563 (coin-cell backed, shares the existing I2C bus —
 *      SDA=6/SCL=7, address 0x51, no conflict with the OLED at 0x3C or
 *      SHT4x at 0x44) keeps real time across power cuts, so it becomes the
 *      trusted source the moment the ESP32 boots, before WiFi/NTP is even
 *      attempted.
 *      Time source priority, every time getCurrentAbsoluteTime() is called:
 *        1. ESP32 internal clock, IF rtcTimeSynced this session (NTP-fresh,
 *           ticks every second in RAM — cheapest, used for the vast
 *           majority of calls during a logging run).
 *        2. PCF8563, IF present and its own lostPower()==false and its
 *           stored epoch looks sane (> RTC_EPOCH_FLOOR). Used whenever the
 *           ESP32 internal clock hasn't been NTP-synced yet this session —
 *           this is what replaces the old "compile time fallback" as the
 *           primary fallback, since it reflects real elapsed time instead
 *           of "whenever this board was last flashed".
 *        3. Compile-time + rtcElapsedSec — last resort, only if the
 *           PCF8563 was never found or genuinely has never been set.
 *      On cold boot, step 2 above is used to SEED the ESP32 internal clock
 *      via settimeofday() immediately, before any WiFi/NTP attempt — so
 *      logging can start immediately with correct real time even if NTP
 *      never succeeds this session, instead of using the old compile-time
 *      fallback + "TIME NOT SYNCED!" warning path. NTP is still attempted
 *      as before and, on success, is the authority (it corrects any PCF8563
 *      drift) and is IMMEDIATELY written back to the PCF8563 via
 *      writeExternalRTC() so the hardware clock itself gets corrected too —
 *      not just the ESP32's RAM copy. That means PCF8563 drift is bounded
 *      by how often NTP succeeds, not by how long it's been since the
 *      module was physically set.
 *      rtcTimeSynced still specifically means "NTP-fresh this session" —
 *      it is intentionally NOT set true just because the PCF8563 seeded the
 *      clock, so the device keeps trying real NTP on every WiFi wake
 *      exactly as F30 intended. A new flag, rtcUsingExternalRtc, tracks
 *      whether the PCF8563 path is what's currently backing the clock, for
 *      display/diagnostics only.
 *  F58 LOCALTIME_R PANIC FIX — localtime() returns a pointer into a single
 *      shared static struct tm buffer owned by the C library. This firmware
 *      calls it from several different places in the same boot session
 *      (drawDataScreen's footer, publishBatch's per-record loop, the F57
 *      PCF8563 conversions, etc.) and in a couple of spots the returned
 *      pointer was held across other calls that themselves invoke
 *      localtime()/gmtime() internally (e.g. Serial.printf formatting
 *      touching other library code, or a PCF8563 read happening between
 *      the call and the strftime() that consumes it) — silently
 *      overwriting the buffer out from under the first caller and, on this
 *      chip, occasionally handing back a struct mid-write, which
 *      strftime()/mktime() would then read as garbage and crash
 *      (Guru Meditation / LoadProhibited, since a bad tm_year or tm_mon can
 *      send a formatting routine off into invalid memory). Fixed by
 *      switching every localtime() call in the firmware to localtime_r()
 *      with its own dedicated on-stack struct tm — each call site now owns
 *      its result outright with no shared global state to race on, and
 *      every conversion is null/range-checked before use.
 *  F59 FOOTER SPLIT INTO Log: / Snt: LINES — the F46 single centered
 *      "DD-MMM-YYYY HH:MM" footer line told you the last *log* time only,
 *      with no visibility into when data was last actually delivered to
 *      the server — easy to misread "logging fine" as "server has this
 *      data" when WiFi/MQTT had actually been failing for hours. Replaced
 *      with two compact left/right-aligned lines:
 *        "Log: DD-MMM HH:MM"   — timestamp of the last record written
 *        "Snt: DD-MMM HH:MM"   — timestamp of the last data the server
 *                                 ACK'd (rtcLastAckEpoch), or "--" if
 *                                 nothing has ever been ACK'd yet.
 *      Both share the same compact "DD-MMM HH:MM" format (no year) to fit
 *      two lines in the footer's vertical space instead of one.
 */

#include <Arduino.h>
#include <SPI.h>
#include <U8g2lib.h>
#include <LittleFS.h>
#include <Preferences.h>
#include <Adafruit_SHT4x.h>
#include <Adafruit_MAX31865.h>
#include <ArduinoJson.h>
#include <time.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <RTClib.h>        // F57: PCF8563 external battery-backed RTC
#include "esp_wifi.h"
#include "esp_bt.h"
#include "esp_mac.h"
#include "esp_system.h"   // F37: for esp_reset_reason()

// ─────────────────────────────────────────────────────────────
// PIN MAP
// ─────────────────────────────────────────────────────────────
#define PIN_SDA       6
#define PIN_SCL       7
#define PIN_BUTTON    2
#define PIN_BATT      3
// F39: PIN_NOKIA_CLK/DIN/CE/DC/RST removed — the Nokia 5110 (SPI) is gone,
// replaced by a 1.3" 128x64 I2C OLED using PIN_SDA/PIN_SCL above (shares the
// I2C bus with the SHT4x sensor). GPIO 8, 9, 10 (previously DC, RST, CE) are
// now genuinely free for future use.
// F57: PCF8563 external RTC also shares this same I2C bus (address 0x51 —
// no conflict with SH1106 @0x3C or SHT4x @0x44). No new pins needed.
#define PIN_MAX_SCK   4
#define PIN_MAX_MOSI  5
#define PIN_MAX_MISO  0
#define PIN_MAX1_CS   20
#define PIN_MAX2_CS   21
#define PIN_BUZZER      1   // F24: Active buzzer on GPIO1
// F27: PWM tone for louder buzzer — resonates diaphragm vs DC HIGH
// 2700Hz is close to most passive buzzers' resonant frequency
// Active buzzers (with internal oscillator) also sound louder with PWM
#define BUZZER_FREQ     2700   // Hz — resonant frequency
#define BUZZER_CHANNEL  0      // LEDC channel 0
#define BUZZER_RES      8      // 8-bit resolution (0-255)
#define BUZZER_DUTY     128    // 50% duty cycle = loudest for square wave

#define RREF      417.0f
#define RNOMINAL  100.0f

// ─────────────────────────────────────────────────────────────
// STORAGE
// ─────────────────────────────────────────────────────────────
#define MAX_RECORDS   100000UL
#define FIFO_TRIM      10000UL
#define DATA_FILE     "/data.bin"

// ─────────────────────────────────────────────────────────────
// PROTOCOL
// ─────────────────────────────────────────────────────────────
#define CONFIG_MAGIC  0x5445
#define CONFIG_VER    5       // F25: alarm_buzz_sec + alarm_max_count added
#define BATT_SAMPLES  16

// ─────────────────────────────────────────────────────────────
// MQTT
// ─────────────────────────────────────────────────────────────
#define MQTT_BROKER "iot.vegacalibrations.com"
#define MQTT_PORT    1883
#define MQTT_USER   "vegauser"
#define MQTT_PASS   "VegaMqtt@2026"

// ─────────────────────────────────────────────────────────────
// DEFAULT WiFi
// ─────────────────────────────────────────────────────────────
#define DEFAULT_SSID "vegaiot"
#define DEFAULT_PASS "vegaiot"

// ─────────────────────────────────────────────────────────────
// TIMING
// ─────────────────────────────────────────────────────────────
#define WIFI_CONNECT_TIMEOUT_MS  15000
#define MQTT_CONNECT_TIMEOUT_MS  15000
#define IDLE_TIMEOUT_MS          10000
#define LONG_PRESS_MS            7000
#define DOUBLE_GAP_MAX_MS        350
#define DEBOUNCE_MS              50
#define CONFIG_WINDOW_MS         4000
#define NTP_TIMEOUT_MS           12000
#define ACK_WAIT_MS              30000
#define WIFI_HEADSTART_SEC       100

// ─────────────────────────────────────────────────────────────
// NTP — IST = UTC+5:30
// ─────────────────────────────────────────────────────────────
#define NTP_SERVER1         "pool.ntp.org"
#define NTP_SERVER2         "time.google.com"
// F26: GMT_OFFSET_SEC must be 0 — TZ env var "IST-5:30" handles IST offset.
// Using 19800 here causes double offset (+5:30 twice) = ~1hr wrong time.
#define GMT_OFFSET_SEC      0
#define DAYLIGHT_OFFSET_SEC 0

// F57: sanity floor for "is this epoch real" checks (same floor used
// throughout the firmware already for the ESP32 RTC — reused here for the
// PCF8563 so both clocks are validated against the same reference point).
#define RTC_EPOCH_FLOOR     1750000000UL

// ─────────────────────────────────────────────────────────────
// BATTERY
// ─────────────────────────────────────────────────────────────
#define BATT_V_MAX   4.15f
#define BATT_V_MIN   3.20f
#define BATT_DIVIDER 2.0f

// ─────────────────────────────────────────────────────────────
// F24: ALARM FLAGS (stored in rtcAlarmFlags bitmask)
// ─────────────────────────────────────────────────────────────
#define ALARM_T1_LOW   0x01   // bit 0
#define ALARM_T1_HIGH  0x02   // bit 1
#define ALARM_T2_LOW   0x04   // bit 2
#define ALARM_T2_HIGH  0x08   // bit 3

// ─────────────────────────────────────────────────────────────
// STRUCTS
// ─────────────────────────────────────────────────────────────
#pragma pack(push, 1)
struct Config {
  uint16_t magic;
  uint16_t version;
  uint32_t interval;
  uint32_t delay;
  float    t_low,    t_high;      // SHT4x internal temp thresholds
  float    h_low,    h_high;      // SHT4x humidity thresholds
  uint8_t  t_en, h_en, wifi_enable, _pad;
  uint32_t wifi_interval;
  uint8_t  t1_en, t2_en;
  float    t1_offset, t2_offset;
  // F24: RTD alarm thresholds — new fields at end of struct
  float    t1_low,  t1_high;  // T1 alarm limits (°C)
  float    t2_low,  t2_high;  // T2 alarm limits (°C)
  // F25: Alarm behaviour config
  uint32_t alarm_buzz_sec;        // how long to buzz per alert event (seconds, default 3)
  uint8_t  alarm_max_count;       // max times to buzz per excursion (default 3, 0=unlimited)
  uint8_t  reserved[3];           // padding to keep struct size aligned (was [8], used 5)
};

struct Record {
  uint32_t record_id;
  uint32_t timestamp;   // absolute IST epoch
  int16_t  temp;        // x10
  int16_t  hum;         // x10
  int16_t  t1;        // x10
  int16_t  t2;        // x10
};
#pragma pack(pop)

// ─────────────────────────────────────────────────────────────
// F48: BOOT LOGO BITMAP
// Dimensions inferred from byte count (448 total bytes = 16 bytes/row x 28
// rows = 128x28px, matching full screen width). If the logo looks wrong or
// garbled on your specific display, this is almost certainly a dimension
// mismatch — try 112x32 or 64x56 instead (both also divide 448 evenly).
// ─────────────────────────────────────────────────────────────
#define PRITHVI_LOGO_W 128
#define PRITHVI_LOGO_H 28

const unsigned char prithvi_logo_bits[] PROGMEM = {
  0x00, 0x00, 0x00, 0x00, 0x00, 0x80, 0x03, 0x00, 0x00, 0x00, 0x00, 0x00,
  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x80, 0x07, 0x00,
  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xF8, 0xFF, 0x80, 0xFF,
  0x7F, 0x80, 0x87, 0xFF, 0xFF, 0xE3, 0x00, 0x78, 0x3E, 0x00, 0xF0, 0xF0,
  0xFC, 0xFF, 0x83, 0xFF, 0xFF, 0x01, 0x83, 0xFF, 0xFF, 0xF3, 0x00, 0x78,
  0x7C, 0x00, 0xF8, 0xF0, 0xFE, 0xFF, 0x07, 0xFF, 0xFF, 0x03, 0xC3, 0xFF,
  0xFF, 0xF1, 0x00, 0x78, 0x7C, 0x00, 0x78, 0xF0, 0xFF, 0xFF, 0x0F, 0xFE,
  0xFF, 0x07, 0xE3, 0xFF, 0xFF, 0xF0, 0x00, 0x78, 0xF8, 0x00, 0x7C, 0xF0,
  0x00, 0x00, 0x0F, 0x00, 0x80, 0x07, 0x00, 0xE0, 0x01, 0xF0, 0x00, 0x78,
  0xF0, 0x00, 0x3E, 0x00, 0x00, 0x00, 0x0E, 0x00, 0x80, 0x87, 0x03, 0xC0,
  0x01, 0xF0, 0x00, 0x78, 0xF0, 0x01, 0x3E, 0xF0, 0x00, 0x00, 0x8E, 0x00,
  0x80, 0x87, 0x07, 0xC0, 0x01, 0xF0, 0x01, 0x78, 0xE0, 0x03, 0x1F, 0xF0,
  0x00, 0x00, 0x8F, 0x01, 0x80, 0x87, 0x07, 0xC0, 0x01, 0xF0, 0xFF, 0x7F,
  0xE0, 0x83, 0x0F, 0xF0, 0xFF, 0xFF, 0x8F, 0xF3, 0xFF, 0x87, 0x07, 0xC0,
  0x01, 0xF0, 0xFF, 0x7F, 0xC0, 0x87, 0x0F, 0xF0, 0xFF, 0xFF, 0x87, 0xE7,
  0xFF, 0x83, 0x07, 0xC0, 0x01, 0xF0, 0xFF, 0x7F, 0x80, 0xCF, 0x07, 0xF0,
  0xFF, 0xFF, 0x83, 0x87, 0xFF, 0x81, 0x07, 0xC0, 0x01, 0xF0, 0x01, 0x78,
  0x80, 0xCF, 0x03, 0xF0, 0xFF, 0xFF, 0x80, 0x07, 0x3F, 0x80, 0x07, 0xC0,
  0x01, 0xF0, 0x00, 0x78, 0x00, 0xFF, 0x03, 0xF0, 0x0F, 0x00, 0x80, 0x07,
  0x3E, 0x80, 0x07, 0xC0, 0x01, 0xF0, 0x00, 0x78, 0x00, 0xFE, 0x01, 0xF0,
  0x0F, 0x00, 0x80, 0x07, 0xFC, 0x80, 0x07, 0xC0, 0x01, 0xF0, 0x00, 0x78,
  0x00, 0xFE, 0x00, 0xF0, 0x0F, 0x00, 0x80, 0x07, 0xF8, 0x81, 0x07, 0xC0,
  0x01, 0xF0, 0x00, 0x78, 0x00, 0xFC, 0x00, 0xF0, 0x0F, 0x00, 0x80, 0x07,
  0xF0, 0x83, 0x07, 0xE0, 0x01, 0xF0, 0x00, 0x78, 0x00, 0x78, 0x00, 0xF0,
  0x0F, 0x00, 0x00, 0x07, 0xC0, 0x87, 0x03, 0xC0, 0x01, 0xE0, 0x00, 0x78,
  0x00, 0x38, 0x00, 0xF0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xE0,
  0x40, 0x78, 0x08, 0x00, 0x30, 0x38, 0x3C, 0x8E, 0x87, 0x01, 0x00, 0x00,
  0x00, 0x00, 0x00, 0x10, 0x61, 0x30, 0x1C, 0x10, 0x6C, 0x04, 0x06, 0x83,
  0xC8, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0xB1, 0x10, 0x14, 0x10,
  0x44, 0x24, 0x32, 0x8E, 0x87, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10,
  0x91, 0x31, 0x22, 0x10, 0x4C, 0x64, 0x26, 0x83, 0x04, 0x03, 0x00, 0x00,
  0x00, 0x00, 0x00, 0xE0, 0x10, 0x11, 0x22, 0x70, 0x38, 0x38, 0x3C, 0x8E,
  0xC8, 0x01, 0x00, 0x00
};

// ─────────────────────────────────────────────────────────────
// OBJECTS
// ─────────────────────────────────────────────────────────────
// F39: 1.3" 128x64 I2C OLED, SH1106 controller assumed. Uses the existing
// Wire.begin(PIN_SDA, PIN_SCL) call in setup() — no separate pins needed
// here since this is hardware I2C. If your module is SSD1306 instead, this
// is the one line to change:
//   U8G2_SSD1306_128X64_NONAME_F_HW_I2C u8g2(U8G2_R0, U8X8_PIN_NONE);
U8G2_SH1106_128X64_NONAME_F_HW_I2C u8g2(U8G2_R0, /* reset=*/ U8X8_PIN_NONE);
Adafruit_SHT4x    sht4x;
Adafruit_MAX31865 max1(PIN_MAX1_CS, PIN_MAX_MOSI, PIN_MAX_MISO, PIN_MAX_SCK);
Adafruit_MAX31865 max2(PIN_MAX2_CS, PIN_MAX_MOSI, PIN_MAX_MISO, PIN_MAX_SCK);
Preferences       prefs;
WiFiClient        wifiClient;
PubSubClient      mqtt(wifiClient);
RTC_PCF8563       pcfRtc;              // F57: external battery-backed RTC

// ─────────────────────────────────────────────────────────────
// DEVICE ID
// ─────────────────────────────────────────────────────────────
char DEVICE_ID[18];

// ─────────────────────────────────────────────────────────────
// WiFi STATE
// ─────────────────────────────────────────────────────────────
String connectedSSID = "";
bool   wifiConnected = false;

// ─────────────────────────────────────────────────────────────
// MQTT TOPICS
// ─────────────────────────────────────────────────────────────
String topicTelemetry;
String topicTelemetryAck;
String topicConfigSet;
String topicConfigAck;
String topicStatus;

// ─────────────────────────────────────────────────────────────
// RTC MEMORY — survives deep sleep, lost on power cut
// ─────────────────────────────────────────────────────────────
RTC_DATA_ATTR uint32_t rtcElapsedSec    = 0;
RTC_DATA_ATTR bool     rtcLoggingActive = false;
RTC_DATA_ATTR uint32_t rtcRecordCount   = 0;
RTC_DATA_ATTR uint32_t rtcLastMqttSend  = 0;
RTC_DATA_ATTR bool     rtcTimeSynced    = false;
RTC_DATA_ATTR uint32_t rtcNextRecordId  = 1;
RTC_DATA_ATTR uint32_t rtcLastAckId     = 0;
RTC_DATA_ATTR uint32_t rtcLastAckEpoch  = 0;
RTC_DATA_ATTR uint32_t rtcFirstRecordId = 1;
RTC_DATA_ATTR bool     rtcWifiEnabled   = true;
RTC_DATA_ATTR uint32_t rtcLastLogEpoch    = 0;
RTC_DATA_ATTR bool     rtcWifiWakePending = false;
// F24: Alarm state survives deep sleep so display always shows last alarm
RTC_DATA_ATTR uint8_t  rtcAlarmFlags     = 0;  // bitmask: ALARM_T1_LOW/HIGH, ALARM_T2_LOW/HIGH
// F25: Buzz count for current alarm event — resets when sensor clears
RTC_DATA_ATTR uint8_t  rtcAlarmBuzzCount = 0;  // increments each time buzzer fires
RTC_DATA_ATTR bool rtcStayAwake = false;
RTC_DATA_ATTR uint8_t rtcWifiStatus  = 0;      // 0=unknown 1=connected+ok 2=wifi failed 3=wifi ok,server unreachable
RTC_DATA_ATTR char    rtcLastSSID[33] = "";    // last successfully connected SSID
// ─────────────────────────────────────────────────────────────
// RUNTIME
// ─────────────────────────────────────────────────────────────
Config config;
bool          displayOn   = true;
uint8_t       displayMode = 0;   // 0=data  1=config  2=location  3=alarm status  4=buzzer config  (wraps at 5)
unsigned long lastActivity = 0;

int  compileYear, compileMonth, compileDay;
int  compileHour, compileMinute, compileSecond;

// F22: Extended location labels
String locLocation = "", locHub = "", locArea = "", locCfa = "", locId = "";

bool   pendingWifiUpdate = false;
String pendingSSID = "", pendingPass = "";

uint8_t t1Fault = 0, t2Fault = 0;

volatile bool     ackReceived = false;
volatile uint32_t ackIdRecv   = 0;

// F57: PCF8563 hardware presence + a "currently backing the clock" flag.
// These are plain globals (not RTC_DATA_ATTR) — presence is re-checked on
// every boot (cheap I2C probe) and the "using it" flag only matters for the
// current session's diagnostics/display, not something that needs to
// survive sleep.
bool pcfRtcPresent      = false;  // module found + responding on I2C
bool rtcUsingExternalRtc = false; // true if PCF8563 (not NTP) currently backs time(NULL)

// =============================================================
// F58: localtime_r() wrapper helpers
// localtime() shares one static struct tm buffer across the whole
// firmware; holding a pointer from it across other calls that can
// themselves touch time.h internals occasionally handed back a
// half-written struct, which crashed strftime()/mktime() downstream.
// Every call site in this file now goes through one of these two helpers
// instead, each using its OWN on-stack struct tm — no shared state, no
// race, and a false return so the caller can always check before using it.
// =============================================================
bool safeLocalTime(time_t epoch, struct tm &out) {
  if (epoch <= 0) return false;
  return localtime_r(&epoch, &out) != nullptr;
}
// Formats epoch straight to a buffer; writes "--" and returns false on any
// invalid input so callers never touch garbage.
bool safeFormatLocalTime(time_t epoch, const char *fmt, char *out, size_t outLen) {
  struct tm ti;
  if (!safeLocalTime(epoch, ti)) { snprintf(out, outLen, "--"); return false; }
  strftime(out, outLen, fmt, &ti);
  return true;
}

// ─────────────────────────────────────────────────────────────
// PROTOTYPES
// ─────────────────────────────────────────────────────────────
void     parseCompileTime();
time_t   compileToEpoch();
time_t   getCurrentAbsoluteTime();
void     initDisplay();
void     initSensor();
void     initRTD();
void     initFS();
void     initBuzzer();
void     initExternalRTC();                          // F57
bool     readExternalRTC(time_t &outEpoch);           // F57
void     writeExternalRTC(time_t epoch);              // F57
void     loadConfig();
void     saveConfig();
void     loadWiFiCredentials(String &s, String &p);
void     saveWiFiCredentials(const String &s, const String &p);
void     buildTopics();
bool     connectWiFi();
void     disconnectWiFi();
bool     connectMQTT();
bool     syncNTPTime(bool silent = false);
void     mqttCallback(char *topic, byte *payload, unsigned int length);
void     applyConfigFromJson(const String &json);
void     applyWiFiUpdate();
void     startLogging();
void     stopLogging();
void     doSensorReading();
void     readRTDSensors(float &r1, float &r2);
void     checkRTDAlarms(float r1, float r2);
bool     isValidRTD(float r);   // F41: RTD physical-range plausibility check
void     buzzAlarmDuration(uint32_t seconds);
extern bool buzzInterrupted;  // F29: set true when button pressed during buzz
bool     sendMqttReport();
bool     publishBatch();
void     trimFIFO();
void     showOLEDMessage(const char *l1, const char *l2);
void     showBootLogo();   // F48: curtain-wipe reveal on manual logging start
void     handleSerial();
void     processCommand(const String &cmd);
String   trimString(const String &s);
void     sendStatus();
void sendDataBinary();
void     clearData();
float    readBatteryPercent();
void     updateDisplay();
void     drawDataScreen(float t, float h, float r1, float r2, uint32_t recs, float batt, bool logging, uint32_t unsent);
void     drawDataScreen();
void     drawConfigScreen();
void     drawLocationScreen();
void     drawAlarmStatusScreen();   // Screen 3: T1/T2 limits + in-range status
void     drawBuzzerConfigScreen();  // Screen 4: buzzer duration + count config
void     loadLocationLabels();
void     saveLocationLabels();
void     drawPlayIcon(uint8_t x, uint8_t y);
void     drawPauseIcon(uint8_t x, uint8_t y);
void     drawWifiIcon(uint8_t x, uint8_t y, uint8_t status, bool small = false);

void     formatTimeFromEpoch(char *out, size_t len, time_t epoch);
void     formatEstimatedTime(char *out, size_t len);
void     runConfigMode();
void     runLoggingSession(esp_sleep_wakeup_cause_t wakeReason);
void     turnDisplayOn();
void     turnDisplayOff();
void     resetIdleTimer();
void     goToDeepSleep(unsigned long wakeAtMs = 0);
int      handleSingleButton();
void     enterMqttSendingMode();
void     toggleWifiMode();
uint32_t countUnsentRecords();
uint32_t getLastRecordTimestamp();

// F37: reset reason diagnostics — turns "why did it reset" from a guess
// into hard evidence. BROWNOUT specifically means the supply voltage sagged
// below the safe threshold, almost always during a current spike (WiFi
// TX/connect is the most common culprit on battery-powered ESP32 setups).
const char* getResetReasonString() {
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON:   return "POWERON (fresh power-up)";
    case ESP_RST_EXT:       return "EXT (external reset pin)";
    case ESP_RST_SW:        return "SW (software restart)";
    case ESP_RST_PANIC:     return "PANIC (crash/exception)";
    case ESP_RST_INT_WDT:   return "INT_WDT (interrupt watchdog)";
    case ESP_RST_TASK_WDT:  return "TASK_WDT (task watchdog)";
    case ESP_RST_WDT:       return "WDT (other watchdog)";
    case ESP_RST_DEEPSLEEP: return "DEEPSLEEP (normal wake)";
    case ESP_RST_BROWNOUT:  return "BROWNOUT (voltage sag!)";
    case ESP_RST_SDIO:      return "SDIO";
    default:                return "UNKNOWN";
  }
}
const char* getResetReasonShort() {
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON:   return "Power-on";
    case ESP_RST_EXT:       return "Ext Reset";
    case ESP_RST_SW:        return "SW Reset";
    case ESP_RST_PANIC:     return "Panic!";
    case ESP_RST_INT_WDT:   return "Int WDT";
    case ESP_RST_TASK_WDT:  return "Task WDT";
    case ESP_RST_WDT:       return "WDT";
    case ESP_RST_DEEPSLEEP: return "DeepSleep";
    case ESP_RST_BROWNOUT:  return "Brownout!";
    case ESP_RST_SDIO:      return "SDIO";
    default:                return "Unknown";
  }
}

// =============================================================
// F57: PCF8563 EXTERNAL RTC HELPERS
// =============================================================
void initExternalRTC() {
  pcfRtcPresent = pcfRtc.begin();
  if (!pcfRtcPresent) {
    Serial.println("[PCF8563] Not found on I2C bus (SDA=6/SCL=7, addr 0x51) — check wiring/battery.");
    return;
  }
  if (pcfRtc.lostPower()) {
    // Fresh module / battery was removed or fully drained / never set.
    Serial.println("[PCF8563] Found, but lostPower()=true — has not been set yet, needs NTP.");
  } else {
    Serial.println("[PCF8563] Found and has a previously-set time.");
  }
}

// Reads the PCF8563 and returns true only if the value looks like a real,
// sane epoch (not lost-power garbage, not stuck at its power-on default).
bool readExternalRTC(time_t &outEpoch) {
  if (!pcfRtcPresent) return false;
  if (pcfRtc.lostPower()) return false;
  DateTime now = pcfRtc.now();
  time_t epoch = now.unixtime();
  if ((uint32_t)epoch < RTC_EPOCH_FLOOR) return false;
  outEpoch = epoch;
  return true;
}

// Writes epoch to the PCF8563. Called right after every successful NTP
// sync so the hardware clock is corrected as often as NTP succeeds, and
// drift never has a chance to accumulate across many power cycles.
void writeExternalRTC(time_t epoch) {
  if (!pcfRtcPresent) return;
  pcfRtc.adjust(DateTime((uint32_t)epoch));
  Serial.printf("[PCF8563] Written: epoch=%lu\n", (uint32_t)epoch);
}

// =============================================================
// SETUP
// =============================================================
void setup() {
  // F26 TIMEZONE FIX: POSIX TZ offsets are inverted from what you'd expect —
  // "IST-5:30" IS the correct string for UTC+5:30 (the offset field is
  // subtracted, not added, per POSIX tzset() rules). The original bug was
  // GMT_OFFSET_SEC=19800 in configTime() combined with this TZ string,
  // which applied +5:30 twice (~1hr extra offset on the displayed time).
  // Fix: GMT_OFFSET_SEC=0 below — the TZ string alone carries the IST offset.
  setenv("TZ", "IST-5:30", 1);
  tzset();

  esp_wifi_stop();
  esp_bt_controller_disable();

  Serial.begin(115200);
  Serial.println("\n\n=== Prithvi TempU-03 v31 (PCF8563) Starting ===");

  uint8_t mac[6];
  esp_efuse_mac_get_default(mac);
  snprintf(DEVICE_ID, sizeof(DEVICE_ID), "%02X%02X%02X%02X%02X%02X",
           mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
  Serial.printf("Device ID : %s\n", DEVICE_ID);
  Serial.printf("[Boot] Reset reason: %s\n", getResetReasonString());

  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(100000);

  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_MAX1_CS, OUTPUT); digitalWrite(PIN_MAX1_CS, HIGH);
  pinMode(PIN_MAX2_CS, OUTPUT); digitalWrite(PIN_MAX2_CS, HIGH);
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);
  analogSetPinAttenuation(PIN_BATT, ADC_11db);

  parseCompileTime();
  buildTopics();
  initDisplay();
  initSensor();
  initRTD();
  initFS();
  initBuzzer();      // F24
  initExternalRTC(); // F57 — must run before any time(NULL)/getCurrentAbsoluteTime() use below
  loadConfig();
  loadLocationLabels();

  esp_sleep_wakeup_cause_t reason = esp_sleep_get_wakeup_cause();
  bool isColdBoot = (reason != ESP_SLEEP_WAKEUP_TIMER && reason != ESP_SLEEP_WAKEUP_GPIO);

  if (isColdBoot) {
    // ── F3: Load persisted state from flash ──────────────────
    prefs.begin("tempu03ack", true);
    rtcLastAckId         = prefs.getUInt("ack_id",         0);
    rtcLastAckEpoch      = prefs.getUInt("ack_epoch",      0);
    rtcWifiEnabled       = prefs.getBool("wifi_en",        true);
    bool flashSynced     = prefs.getBool("time_synced",    false);
    uint32_t savedNextId = prefs.getUInt("next_record_id", 0);
    bool wasLogging      = prefs.getBool("logging_active", false);  // F33
    prefs.end();

    // Reset volatile RTC state
    rtcElapsedSec      = 0;
    rtcLastMqttSend    = 0;
    // F33: rtcLoggingActive is RTC memory, which does NOT survive a true
    // reset (only deep sleep does). Previously this was hardcoded to false,
    // so ANY unintended reset — brownout during a WiFi transmit burst, a
    // loose connection, a firmware fault — silently dropped the device into
    // idle config mode with no visible message, staying there until someone
    // noticed and manually triple-pressed to restart logging. Restoring
    // from the flash-persisted flag below lets the device auto-resume.
    rtcLoggingActive   = wasLogging;
    rtcFirstRecordId   = 1;
    rtcLastLogEpoch    = 0;
    rtcTimeSynced      = false;
    rtcNextRecordId    = 1;
    rtcWifiWakePending = false;
    rtcRecordCount     = 0;
    rtcAlarmFlags      = 0;   // F24: clear alarms on cold boot
    rtcAlarmBuzzCount  = 0;   // F25: clear buzz count on cold boot
    rtcUsingExternalRtc = false;

    // ── F18 + F57: Validate ESP32 RTC, seed from PCF8563 if needed ───
    // Old F18 logic only had two options on a bad/unsynced ESP32 clock:
    // trust it (if flash said synced + epoch looked sane) or fall back to
    // compile time. F57 inserts a much better middle option: the PCF8563,
    // which — unlike the ESP32's internal clock — survives a full power
    // cut, so it reflects real elapsed time instead of "whenever this
    // board was last flashed".
    if (flashSynced && (uint32_t)time(NULL) > RTC_EPOCH_FLOOR) {
      rtcTimeSynced = true;
      Serial.printf("[Boot] ESP32 RTC valid. time(NULL)=%lu\n", (uint32_t)time(NULL));
    } else {
      time_t pcfEpoch;
      if (readExternalRTC(pcfEpoch)) {
        struct timeval tv;
        tv.tv_sec  = pcfEpoch;
        tv.tv_usec = 0;
        settimeofday(&tv, NULL);
        rtcUsingExternalRtc = true;
        // Deliberately NOT setting rtcTimeSynced=true here — that flag
        // means "NTP-fresh this session" (see F57/F30 notes). The device
        // still attempts real NTP below and, on success, both corrects
        // this seed and writes the corrected value back to the PCF8563.
        Serial.printf("[Boot] ESP32 RTC invalid — seeded from PCF8563: epoch=%lu\n",
                      (uint32_t)pcfEpoch);
      } else {
        // Neither the ESP32 RTC nor the PCF8563 have anything trustworthy —
        // this is the true last-resort path now (previously the default).
        struct timeval tv;
        tv.tv_sec  = (time_t)compileToEpoch();
        tv.tv_usec = 0;
        settimeofday(&tv, NULL);
        Serial.printf("[Boot] No valid ESP32 RTC or PCF8563 — compile time fallback set: %lu\n",
                      (uint32_t)tv.tv_sec);
      }
    }

    // ── F1+F2: Restore record state from file ────────────────
    File f = LittleFS.open(DATA_FILE, "r");
    if (f && f.size() >= sizeof(Record)) {
      uint32_t fileRecs = f.size() / sizeof(Record);
      rtcRecordCount = fileRecs;
      f.seek((fileRecs - 1) * sizeof(Record));
      Record last;
      if (f.read((uint8_t *)&last, sizeof(Record)) == sizeof(Record)) {
        rtcNextRecordId  = last.record_id + 1;
        rtcFirstRecordId = (fileRecs > 0) ? last.record_id - fileRecs + 1 : 1;
        rtcLastLogEpoch  = last.timestamp;
        Serial.printf("[Boot] File: recs=%lu  last_id=%lu  next_id=%lu\n",
                      fileRecs, last.record_id, rtcNextRecordId);
      } else {
        rtcNextRecordId = (savedNextId > 0) ? savedNextId : rtcLastAckId + 1;
      }
      f.close();
    } else {
      if (f) f.close();
      rtcNextRecordId = (savedNextId > 0) ? savedNextId : rtcLastAckId + 1;
      Serial.printf("[Boot] No file. next_record_id=%lu\n", rtcNextRecordId);
    }

    // F19+F30: Immediate NTP on cold boot, now with retries. With F57, this
    // is no longer the only thing standing between the device and a wrong
    // clock (the PCF8563 seed above already gives a real, if slightly
    // stale, time) — but NTP is still attempted so the clock gets corrected
    // to the true current second and the PCF8563 itself gets refreshed.
    if (!rtcTimeSynced && rtcWifiEnabled) {
      for (uint8_t attempt = 1; attempt <= 3 && !rtcTimeSynced; attempt++) {
        Serial.printf("[Boot] NTP sync attempt %u/3...\n", attempt);
        if (connectWiFi()) {
          syncNTPTime(true);
          disconnectWiFi();
        }
        if (!rtcTimeSynced && attempt < 3) delay(2000);
      }
      if (!rtcTimeSynced) {
        Serial.printf("[Boot] NTP failed after 3 attempts — running on %s\n",
                      rtcUsingExternalRtc ? "PCF8563 time" : "compile-time fallback");
      }
    }

    Serial.printf("[Boot] ack_id=%lu  epoch=%lu  wifi=%s  unsent=%lu\n",
                  rtcLastAckId, rtcLastAckEpoch,
                  rtcWifiEnabled ? "ON" : "OFF", countUnsentRecords());

    // F33: AUTO-RESUME LOGGING AFTER UNEXPECTED RESET
    // If we were logging before this reset, resume immediately instead of
    // dropping into idle config mode and waiting for someone to notice.
    // Takes one sensor reading now and goes back to sleep on the normal
    // wall-clock-anchored schedule — from here on it behaves exactly like
    // any other logging session.
    if (wasLogging) {
      Serial.printf("[Boot] Logging was active before reset — auto-resuming (F33). Reset reason: %s\n",
                    getResetReasonString());
      showOLEDMessage("Auto-Resumed", getResetReasonShort());
      delay(1500);
      rtcLoggingActive = true;
      doSensorReading();
      goToDeepSleep(0);
      // goToDeepSleep() never returns
    }
  }

  Serial.printf("[Boot] Interval:%lus  SendInterval:%lus  WiFi:%s  Recs:%lu  Unsent:%lu\n",
                config.interval, config.wifi_interval,
                rtcWifiEnabled ? "ON" : "OFF",
                rtcRecordCount, countUnsentRecords());

  if (rtcLoggingActive) runLoggingSession(reason);
  else                  runConfigMode();
}

void loop() { delay(10); }

// =============================================================
// TOPICS
// =============================================================
void buildTopics() {
  topicTelemetry    = String("data/") + DEVICE_ID + "/telemetry";
  topicTelemetryAck = String("data/") + DEVICE_ID + "/telemetry/ack";
  topicConfigSet    = String("data/") + DEVICE_ID + "/config/set";
  topicConfigAck    = String("data/") + DEVICE_ID + "/config/ack";
  topicStatus       = String("data/") + DEVICE_ID + "/status";
}

// =============================================================
// WiFi
// =============================================================
// F30: Saved field credentials tried FIRST. Previously DEFAULT_SSID was
// always tried first, burning a guaranteed ~8s on a network most deployed
// devices don't even use — that wasted time was shrinking the effective
// window left for NTP sync during the cold-boot retry loop, contributing
// to inconsistent/"random" sync success right after power-up.
bool connectWiFi() {
  esp_wifi_start();
  WiFi.mode(WIFI_STA);

  String ssid, pass;
  loadWiFiCredentials(ssid, pass);
  if (ssid.length()) {
    WiFi.begin(ssid.c_str(), pass.c_str());
    unsigned long start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < WIFI_CONNECT_TIMEOUT_MS)
      { delay(300); Serial.print("."); }
    Serial.println();
    if (WiFi.status() == WL_CONNECTED) {
      connectedSSID = ssid; wifiConnected = true;
      rtcWifiStatus = 1;   // ← ADD
      strncpy(rtcLastSSID, ssid.c_str(), sizeof(rtcLastSSID) - 1);
      rtcLastSSID[sizeof(rtcLastSSID) - 1] = '\0';      
      Serial.printf("[WiFi] Connected: %s  IP:%s  RSSI:%ddBm\n",
                    ssid.c_str(), WiFi.localIP().toString().c_str(), WiFi.RSSI());
      return true;
    }
  }

  // Fallback: factory default credentials, tried last
  WiFi.disconnect(true); delay(300);
  WiFi.begin(DEFAULT_SSID, DEFAULT_PASS);
  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 8000)
    { delay(300); Serial.print("."); }
  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    connectedSSID = DEFAULT_SSID; wifiConnected = true;
    rtcWifiStatus = 1; 
    strncpy(rtcLastSSID, DEFAULT_SSID, sizeof(rtcLastSSID) - 1);   // ← ADD
    rtcLastSSID[sizeof(rtcLastSSID) - 1] = '\0';                  // ← ADD
    Serial.printf("[WiFi] Connected: %s  IP:%s  RSSI:%ddBm\n",
                  DEFAULT_SSID, WiFi.localIP().toString().c_str(), WiFi.RSSI());
    return true;
  }

  Serial.println("[WiFi] Failed.");
  wifiConnected = false;
  rtcWifiStatus = 2; 
  return false;
}

void disconnectWiFi() {
  if (mqtt.connected()) mqtt.disconnect();
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
  esp_wifi_stop();
  wifiConnected = false;
  connectedSSID = "";
}

// =============================================================
// NTP SYNC — F14 FIXED, F57 now also writes PCF8563 on success
//
// ROOT CAUSE OF TIME DRIFT:
//   Old code called configTime() only on first sync, then waited for
//   getLocalTime() to return true. But getLocalTime() returns true the
//   moment the RTC has ANY valid-looking time — including the compile-time
//   fallback. The SNTP background task may not have received a real NTP
//   packet yet. Result: rtcTimeSynced=true gets set with compile-time
//   baked in, causing a permanent offset matching "time since last flash".
//
// FIX:
//   Always call configTime() to start/restart the SNTP background task.
//   Wait in a loop until mktime(&ti) returns epoch > RTC_EPOCH_FLOOR.
//   This guarantees a real NTP packet was received — not compile-time.
//   Then apply settimeofday() for a single precise correction regardless
//   of whether this is a first sync or re-sync. No background task left
//   running to cause unexpected jumps between sleep cycles.
// =============================================================
bool syncNTPTime(bool silent) {
  if (!silent) showOLEDMessage("Syncing Time", "NTP...");

  // Always restart SNTP task to get fresh NTP packet
  configTime(GMT_OFFSET_SEC, DAYLIGHT_OFFSET_SEC, NTP_SERVER1, NTP_SERVER2);

  // F31 FIX: ESP32's configTime() internally calls its own setTimeZone()
  // using the two offset args above, which does setenv("TZ",...); tzset();
  // and OVERWRITES the "IST-5:30" TZ we set in setup() — replacing it with
  // something like "UTC0". This happens on every call, whether or not the
  // NTP handshake that follows actually succeeds. Left alone, every local
  // time conversion for the rest of this boot session (OLED, Serial logs,
  // outgoing MQTT record timestamps) silently reads back as UTC instead of
  // IST. Re-apply our TZ string right away so nothing downstream is affected.
  setenv("TZ", "IST-5:30", 1);
  tzset();

  Serial.println("[NTP] configTime() called — waiting for real NTP packet...");

  unsigned long start = millis();
  struct tm ti;
  time_t ntpNow = 0;

  // Wait until we get a time that is clearly post-2025 — i.e. real NTP,
  // not the compile-time fallback which would be close to the flash date.
  // F34 FIX: getLocalTime() defaults to blocking up to 5000ms INTERNALLY
  // every single call when time isn't ready yet. With no timeout argument,
  // one or two calls could eat almost this entire loop's budget by
  // themselves, leaving barely any real retries — even though F30/F31 fixed
  // the WiFi ordering and TZ handling, this alone was still strangling the
  // actual NTP polling. Passing a short internal timeout here lets this loop
  // poll frequently across the full NTP_TIMEOUT_MS window instead.
  while (millis() - start < NTP_TIMEOUT_MS) {
    if (getLocalTime(&ti, 250)) {
      ntpNow = mktime(&ti);
      if ((uint32_t)ntpNow > RTC_EPOCH_FLOOR) break;  // real NTP packet received
      Serial.printf(".");
    }
    delay(200);
  }
  Serial.println();

  if ((uint32_t)ntpNow <= RTC_EPOCH_FLOOR) {
    Serial.printf("[NTP] Failed. Got epoch=%lu (too old — compile-time?)\n",
                  (uint32_t)ntpNow);
    return false;
  }

  // Apply as a single one-shot correction — no background drift task
  struct timeval tv;
  tv.tv_sec  = ntpNow;
  tv.tv_usec = 0;
  settimeofday(&tv, NULL);

  rtcTimeSynced = true;
  rtcUsingExternalRtc = false;  // F57: NTP is authoritative again this session

  prefs.begin("tempu03ack", false);
  prefs.putBool("time_synced", true);
  prefs.end();

  // F57: correct the PCF8563 too, every time NTP succeeds — this is what
  // keeps the hardware clock's drift bounded by "how often NTP succeeds"
  // instead of "how long since it was last physically set".
  writeExternalRTC(ntpNow);

  char buf[32];
  strftime(buf, sizeof(buf), "%Y-%m-%d %H:%M:%S", &ti);
  Serial.printf("[NTP] Synced: epoch=%lu  time=%s\n", (uint32_t)ntpNow, buf);
  if (!silent) { showOLEDMessage("Time Synced!", buf); delay(800); }
  return true;
}

// =============================================================
// MQTT CONNECT
// =============================================================
bool connectMQTT() {
  mqtt.setServer(MQTT_BROKER, MQTT_PORT);
  mqtt.setCallback(mqttCallback);
  mqtt.setBufferSize(4096);

  String lwt = "{\"device_id\":\"" + String(DEVICE_ID) + "\",\"status\":\"offline\"}";
  unsigned long start = millis();

  while (!mqtt.connected() && millis() - start < MQTT_CONNECT_TIMEOUT_MS) {
    if (mqtt.connect(DEVICE_ID, MQTT_USER, MQTT_PASS,
                     topicStatus.c_str(), 1, true, lwt.c_str())) {
      mqtt.subscribe(topicConfigSet.c_str(),    1);
      mqtt.subscribe(topicTelemetryAck.c_str(), 1);
      String online = "{\"device_id\":\"" + String(DEVICE_ID) +
                      "\",\"status\":\"online\",\"ssid\":\"" + connectedSSID + "\"}";
      mqtt.publish(topicStatus.c_str(), online.c_str(), true);
      Serial.println("[MQTT] Connected.");
      rtcWifiStatus = 1;
      return true;
    }
    delay(2000);
  }
  Serial.printf("[MQTT] Failed. state=%d\n", mqtt.state());
  rtcWifiStatus = 3; 
  return false;
}

// =============================================================
// MQTT CALLBACK
// =============================================================
void mqttCallback(char *topic, byte *payload, unsigned int length) {
  if (!length) return;
  String msg;
  for (unsigned int i = 0; i < length; i++) msg += (char)payload[i];
  String t = String(topic);

  if (t == topicTelemetryAck) {
    JsonDocument doc;
    if (deserializeJson(doc, msg) != DeserializationError::Ok) {
      Serial.println("[ACK] JSON parse failed");
      ackReceived = true; ackIdRecv = rtcLastAckId; return;
    }
    if (!doc["ok"].as<bool>()) {
      const char *err = doc["error"] | "unknown";
      Serial.printf("[ACK] Server rejected: %s\n", err);
      ackReceived = true; ackIdRecv = rtcLastAckId; return;
    }
    uint32_t newAckId  = doc["ack_id"].as<uint32_t>();
    const char *lastTs = doc["last_ts"] | "";
    if (newAckId > rtcLastAckId) {
      rtcLastAckId = newAckId;

       if (rtcNextRecordId <= rtcLastAckId) {
    rtcNextRecordId = rtcLastAckId + 1;
    Serial.printf("[ACK] next_record_id corrected to %lu after flash\n", rtcNextRecordId);
    // Flash mein bhi save karo
    prefs.begin("tempu03ack", false);
    prefs.putUInt("next_record_id", rtcNextRecordId);
    prefs.end();
  }
      if (strlen(lastTs) >= 19) {
        struct tm t2 = {0};
        sscanf(lastTs, "%d-%d-%d %d:%d:%d",
               &t2.tm_year, &t2.tm_mon, &t2.tm_mday,
               &t2.tm_hour, &t2.tm_min, &t2.tm_sec);
        t2.tm_year -= 1900; t2.tm_mon -= 1; t2.tm_isdst = -1;
        rtcLastAckEpoch = (uint32_t)mktime(&t2);
      }
      prefs.begin("tempu03ack", false);
      prefs.putUInt("ack_id",    rtcLastAckId);
      prefs.putUInt("ack_epoch", rtcLastAckEpoch);
      prefs.end();
      Serial.printf("[ACK] VALID  ack_id=%lu  last_ts=%s\n", rtcLastAckId, lastTs);
    } else {
      Serial.printf("[ACK] Stale/duplicate  received=%lu  current=%lu\n",
                    newAckId, rtcLastAckId);
    }
    ackReceived = true; ackIdRecv = newAckId; return;
  }

  if (t == topicConfigSet) applyConfigFromJson(msg);
}

// =============================================================
// APPLY CONFIG JSON
// F24: t1_low, t1_high, t2_low, t2_high added
// =============================================================
void applyConfigFromJson(const String &json) {
  JsonDocument doc;
  if (deserializeJson(doc, json) != DeserializationError::Ok) {
    mqtt.publish(topicConfigAck.c_str(), "{\"ok\":false,\"error\":\"parse\"}");
    return;
  }
  bool changed = false;
  if (doc["interval"].is<uint32_t>() && (uint32_t)doc["interval"] >= 5)
    { config.interval = doc["interval"]; changed = true; }
  if (doc["wifi_interval"].is<uint32_t>() && (uint32_t)doc["wifi_interval"] >= 10)
    { config.wifi_interval = doc["wifi_interval"]; changed = true; }
  if (!doc["t_low"].isNull())       { config.t_low       = doc["t_low"];       changed = true; }
  if (!doc["t_high"].isNull())      { config.t_high      = doc["t_high"];      changed = true; }
  if (!doc["h_low"].isNull())       { config.h_low       = doc["h_low"];       changed = true; }
  if (!doc["h_high"].isNull())      { config.h_high      = doc["h_high"];      changed = true; }
  if (!doc["t_en"].isNull())        { config.t_en        = doc["t_en"];        changed = true; }
  if (!doc["h_en"].isNull())        { config.h_en        = doc["h_en"];        changed = true; }
  if (!doc["wifi_enable"].isNull()) { config.wifi_enable = doc["wifi_enable"]; changed = true; }
  if (!doc["t1_en"].isNull())     { config.t1_en     = doc["t1_en"];     changed = true; }
  if (!doc["t2_en"].isNull())     { config.t2_en     = doc["t2_en"];     changed = true; }
  if (!doc["t1_offset"].isNull()) { config.t1_offset = doc["t1_offset"]; changed = true; }
  if (!doc["t2_offset"].isNull()) { config.t2_offset = doc["t2_offset"]; changed = true; }
  // F24: RTD alarm threshold fields
  if (!doc["t1_low"].isNull())    { config.t1_low    = doc["t1_low"];    changed = true; }
  if (!doc["t1_high"].isNull())   { config.t1_high   = doc["t1_high"];   changed = true; }
  if (!doc["t2_low"].isNull())    { config.t2_low    = doc["t2_low"];    changed = true; }
  if (!doc["t2_high"].isNull())   { config.t2_high   = doc["t2_high"];   changed = true; }
  // F25: Alarm behaviour fields
  if (!doc["alarm_buzz_sec"].isNull())  { config.alarm_buzz_sec  = doc["alarm_buzz_sec"];  changed = true; }
  if (!doc["alarm_max_count"].isNull()) { config.alarm_max_count = doc["alarm_max_count"]; changed = true; }
  if (!doc["wifi_ssid"].isNull() && !doc["wifi_pass"].isNull()) {
    String newSsid = doc["wifi_ssid"].as<String>();
    String newPass = doc["wifi_pass"].as<String>();
    // F38 FIX: previously this unconditionally triggered applyWiFiUpdate(),
    // which does a LIVE WiFi.disconnect()+WiFi.begin() — even if the new
    // SSID is identical to the one we're already connected to. A RETAINED
    // MQTT message on this config topic gets redelivered on every single
    // subscribe (i.e. every MQTT connect), so this was tearing down and
    // rebuilding the WiFi connection mid-session, every single time —
    // racing with the connection mqtt.loop()/publishBatch() were actively
    // using. That race is what produced "wifi:sta is connecting, cannot
    // set config" and the Guru Meditation crashes that followed it.
    // Comparing against saved flash credentials isn't sufficient here since
    // this device often connects via DEFAULT_SSID with no saved credentials
    // at all — comparing against connectedSSID (this session's actual live
    // connection) is what actually detects "nothing really changed".
    if (newSsid != connectedSSID) {
      pendingSSID = newSsid;
      pendingPass = newPass;
      pendingWifiUpdate = true;
    } else {
      Serial.println("[Config] wifi_ssid matches current connection — ignoring (likely a retained MQTT message)");
    }
  }
  if (!doc["location_labels"].isNull()) {
    JsonObject loc = doc["location_labels"];
    if (!loc["location"].isNull()) locLocation = loc["location"].as<String>();
    if (!loc["hub"].isNull())      locHub      = loc["hub"].as<String>();
    if (!loc["area"].isNull())     locArea     = loc["area"].as<String>();
    if (!loc["cfa"].isNull())      locCfa      = loc["cfa"].as<String>();
    if (!loc["id"].isNull())       locId       = loc["id"].as<String>();
    saveLocationLabels();
  }
  if (changed) saveConfig();

  String ack = "{\"ok\":true,\"device_id\":\"" + String(DEVICE_ID) +
               "\",\"interval\":" + String(config.interval) +
               ",\"send_interval\":" + String(config.wifi_interval) + "}";
  mqtt.publish(topicConfigAck.c_str(), ack.c_str());
  showOLEDMessage("Config Updated", "Saved");
  delay(800);
  updateDisplay();
}

void applyWiFiUpdate() {
  pendingWifiUpdate = false;
  String oldS, oldP;
  loadWiFiCredentials(oldS, oldP);
  WiFi.disconnect(true); delay(500);
  WiFi.begin(pendingSSID.c_str(), pendingPass.c_str());
  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < WIFI_CONNECT_TIMEOUT_MS) delay(300);
  if (WiFi.status() == WL_CONNECTED) {
    saveWiFiCredentials(pendingSSID, pendingPass);
    connectedSSID = pendingSSID; wifiConnected = true;
    showOLEDMessage("WiFi Updated!", pendingSSID.c_str());
  ledcWrite(PIN_BUZZER, BUZZER_DUTY); delay(200);
  ledcWrite(PIN_BUZZER, 0);           delay(150);
  ledcWrite(PIN_BUZZER, BUZZER_DUTY); delay(200);
  ledcWrite(PIN_BUZZER, 0);
  
    connectMQTT();
  } else {
    WiFi.begin(oldS.length() ? oldS.c_str() : DEFAULT_SSID,
               oldP.length() ? oldP.c_str() : DEFAULT_PASS);
    start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < WIFI_CONNECT_TIMEOUT_MS) delay(300);
    wifiConnected = (WiFi.status() == WL_CONNECTED);
    if (wifiConnected) connectMQTT();
  }
  delay(800); updateDisplay();
}

// =============================================================
// WiFi MODE TOGGLE
// =============================================================
void toggleWifiMode() {
  rtcWifiEnabled = !rtcWifiEnabled;
  prefs.begin("tempu03ack", false);
  prefs.putBool("wifi_en", rtcWifiEnabled);
  prefs.end();
  Serial.printf("[WiFi Mode] %s\n", rtcWifiEnabled ? "ENABLED" : "DISABLED");
  showOLEDMessage("WiFi Mode", rtcWifiEnabled ? "ENABLED" : "DISABLED");
  delay(1500);
  updateDisplay();
}

// =============================================================
// BUTTON STATE MACHINE
// =============================================================
int handleSingleButton() {
  static bool lastBtn = HIGH;
  static unsigned long pressStart = 0, lastRelease = 0;
  static int  pressCount = 0;
  static bool longHandled = false;
  bool btn = digitalRead(PIN_BUTTON);

  if (btn == LOW && lastBtn == HIGH)
    { pressStart = millis(); longHandled = false; lastBtn = btn; resetIdleTimer(); return 0; }
  if (btn == LOW && lastBtn == LOW && !longHandled) {
    if (millis() - pressStart >= LONG_PRESS_MS)
      { longHandled = true; pressCount = 0; lastRelease = 0; return -1; }
    return 0;
  }
  if (btn == HIGH && lastBtn == LOW) {
    unsigned long dur = millis() - pressStart; lastBtn = btn;
    if (longHandled || dur < DEBOUNCE_MS) return 0;
    pressCount++; lastRelease = millis(); return 0;
  }
  if (pressCount > 0 && millis() - lastRelease > DOUBLE_GAP_MAX_MS) {
    int r = pressCount; pressCount = 0; lastRelease = 0;
    return (r >= 1 && r <= 3) ? r : 0;
  }
  return 0;
}

// =============================================================
// CONFIG MODE
// =============================================================
void runConfigMode() {
  turnDisplayOn(); displayMode = 0; resetIdleTimer();
  while (true) {
    handleSerial();
    int a = handleSingleButton();
    if      (a == 1)  { displayMode = (displayMode + 1) % 5; updateDisplay(); }
    else if (a == 2)  { toggleWifiMode(); }
    else if (a == 3)  { startLogging(); return; }
    else if (a == -1) { enterMqttSendingMode(); }

    if (!rtcStayAwake && millis() - lastActivity >= IDLE_TIMEOUT_MS) {
      Serial.println("[Config] Idle timeout, sleeping");
      turnDisplayOff();
      goToDeepSleep();
      return;
    }

    if (!displayOn && digitalRead(PIN_BUTTON) == LOW) {
      turnDisplayOn(); displayMode = 0; updateDisplay(); resetIdleTimer();
      while (digitalRead(PIN_BUTTON) == LOW) delay(10);
    }
    delay(10);
  }
}

// =============================================================
// LOGGING SESSION
// =============================================================
void runLoggingSession(esp_sleep_wakeup_cause_t wakeReason) {
  if (wakeReason == ESP_SLEEP_WAKEUP_TIMER && !rtcStayAwake) {

    if (rtcWifiWakePending) {
      Serial.println("[PHASE2] WiFi-only wake — sending data...");
      rtcWifiWakePending = false;
      if (rtcWifiEnabled && config.wifi_enable) {
        if (sendMqttReport()) rtcLastMqttSend = rtcElapsedSec;
      }
      Serial.println("[PHASE2] Done. Sleeping until next log boundary...");
      goToDeepSleep(0);
      return;
    }

    doSensorReading();

    bool wifiDue = rtcWifiEnabled &&
                   config.wifi_enable &&
                   config.wifi_interval > 0 &&
                   (rtcElapsedSec - rtcLastMqttSend >= config.wifi_interval);

    if (wifiDue && config.interval >= WIFI_HEADSTART_SEC) {
      rtcWifiWakePending = true;
      uint32_t partialSleep = config.interval - WIFI_HEADSTART_SEC;
      if (partialSleep < 5) partialSleep = 5;
      uint64_t sleepUs = (uint64_t)partialSleep * 1000000ULL;
      Serial.printf("[PHASE1] WiFi due. Partial sleep %lus before WiFi wake.\n", partialSleep);
      uint64_t gpioMask = (1ULL << PIN_BUTTON);
      esp_deep_sleep_enable_gpio_wakeup(gpioMask, ESP_GPIO_WAKEUP_GPIO_LOW);
      esp_sleep_enable_timer_wakeup(sleepUs);
      esp_sleep_pd_config(ESP_PD_DOMAIN_XTAL, ESP_PD_OPTION_OFF);
      Serial.flush(); delay(10);
      esp_deep_sleep_start();
      return;
    } else if (wifiDue && config.interval < WIFI_HEADSTART_SEC) {
      Serial.println("[PHASE1] WiFi due. Interval too short for two-phase, sending now...");
      if (sendMqttReport()) rtcLastMqttSend = rtcElapsedSec;
    }

    goToDeepSleep(0);
    return;
  }

  // Button wake
  delay(DEBOUNCE_MS); turnDisplayOn(); displayMode = 0;
  updateDisplay(); resetIdleTimer();
  while (true) {
    handleSerial();
    int a = handleSingleButton();
    if      (a == 1)  { displayMode = (displayMode + 1) % 5; updateDisplay(); resetIdleTimer(); }
    else if (a == 2)  { toggleWifiMode(); resetIdleTimer(); }
    else if (a == 3)  {
      stopLogging(); turnDisplayOn(); displayMode = 0;
      updateDisplay(); resetIdleTimer(); runConfigMode(); return;
    }
    else if (a == -1) { enterMqttSendingMode(); resetIdleTimer(); }
    if (!rtcStayAwake && millis() - lastActivity >= IDLE_TIMEOUT_MS) {
      // F32 FIX: this branch used to call goToDeepSleep() directly with no
      // turnDisplayOff() first — unlike the otherwise-identical idle-timeout
      // path in runConfigMode(). The Nokia 5110 stays in whatever state it
      // was last driven to, and since the ESP32 goes dark right after, there
      // is no further SPI traffic to blank it. Result: if you wake the
      // device with the button while logging, look at a screen, and let it
      // idle out, the display keeps showing that frozen screen — drawing
      // power — for the entire sleep interval until the next wake event.
      Serial.println("[Logging] Idle timeout, sleeping");
      turnDisplayOff();
      goToDeepSleep();
    }
    delay(10);
  }
}

// =============================================================
// DEEP SLEEP
// F24: Buzzer forced OFF before sleep — prevents stuck-on drain
// =============================================================
void goToDeepSleep(unsigned long wakeAtMs) {
  Serial.println("[Sleep] Going to sleep...");

  // F24+F27: Always ensure buzzer is off before sleeping (LEDC)
  ledcWrite(PIN_BUZZER, 0);

  uint64_t gpioMask = (1ULL << PIN_BUTTON);
  esp_deep_sleep_enable_gpio_wakeup(gpioMask, ESP_GPIO_WAKEUP_GPIO_LOW);

  if (rtcLoggingActive) {
    uint64_t sleepUs = 0;
    if (rtcTimeSynced) {
      time_t now = time(NULL);
      uint32_t iv = config.interval;
      if (iv < 1) iv = 1;
      time_t nextBoundary = ((now / iv) + 1) * iv;
      time_t sleepSec     = nextBoundary - now;
      if (sleepSec <= 0) sleepSec = iv;
      if (sleepSec > (time_t)iv * 2) sleepSec = iv;
      sleepUs = (uint64_t)sleepSec * 1000000ULL;
      Serial.printf("[Sleep] Anchor: now=%lu  next=%lu  sleep=%lds\n",
                    (uint32_t)now, (uint32_t)nextBoundary, (long)sleepSec);
    } else {
      uint64_t full = (uint64_t)config.interval * 1000000ULL;
      if (wakeAtMs > 0) {
        unsigned long awakeMs = millis() - wakeAtMs;
        if (awakeMs < config.interval * 1000UL)
          full -= (uint64_t)awakeMs * 1000ULL;
      }
      sleepUs = (full < 1000000ULL) ? 1000000ULL : full;
      Serial.printf("[Sleep] No RTC, fallback sleep %.1fs\n", sleepUs / 1e6);
    }
    esp_sleep_enable_timer_wakeup(sleepUs);
    Serial.printf("[Sleep] Timer %.1fs\n", sleepUs / 1e6);
  }

  esp_sleep_pd_config(ESP_PD_DOMAIN_XTAL, ESP_PD_OPTION_OFF);
  Serial.flush(); delay(10);
  esp_deep_sleep_start();
}

// =============================================================
// START LOGGING
// =============================================================
void startLogging() {
  // F50: boot logo now fires automatically from turnDisplayOn() itself
  // (see F50 note there) whenever the screen was actually off — no longer
  // called explicitly here, since by the time this function runs, the
  // screen is typically already on (runConfigMode() turned it on to show
  // the config screen the user was looking at before triple-pressing).

  // F30: NTP retry loop — cold boot / just-powered-on WiFi conditions are
  // less reliable than steady-state wake conditions, so give sync a few
  // tries before accepting the compile-time fallback.
  bool rtcValid = rtcTimeSynced && ((uint32_t)time(NULL) > RTC_EPOCH_FLOOR);
  if (rtcWifiEnabled && !rtcValid) {
    for (uint8_t attempt = 1; attempt <= 3 && !rtcTimeSynced; attempt++) {
      Serial.printf("[StartLogging] NTP sync attempt %u/3...\n", attempt);
      if (connectWiFi()) { syncNTPTime(); disconnectWiFi(); }
      if (!rtcTimeSynced && attempt < 3) delay(2000);
    }
  }

  // F57: if NTP still hasn't succeeded, try the PCF8563 before giving up
  // to the compile-time fallback — same priority order used at cold boot.
  bool timeSyncFailed = false;
  if (!rtcTimeSynced) {
    time_t pcfEpoch;
    if (readExternalRTC(pcfEpoch)) {
      struct timeval tv;
      tv.tv_sec  = pcfEpoch;
      tv.tv_usec = 0;
      settimeofday(&tv, NULL);
      rtcUsingExternalRtc = true;
      Serial.printf("[StartLogging] NTP unavailable — using PCF8563 time: %lu\n", (uint32_t)pcfEpoch);
      // Not a failure from the user's point of view — real time, just not
      // NTP-fresh this exact second. Only flag as "not synced" below if
      // even the PCF8563 has nothing usable.
    } else {
      // F30 FIX (unchanged): this branch used to set rtcTimeSynced = true
      // right after applying the compile-time fallback. Because the
      // firmware's compile date is always > RTC_EPOCH_FLOOR, that fake
      // "synced" flag passed every downstream validity check, so the
      // device fully trusted a clock anchored to whenever it was last
      // flashed. rtcTimeSynced is intentionally left FALSE here so the
      // device keeps retrying real NTP on every future WiFi wake instead
      // of trusting this fallback.
      struct timeval tv;
      tv.tv_sec  = (time_t)compileToEpoch();
      tv.tv_usec = 0;
      settimeofday(&tv, NULL);
      timeSyncFailed = true;
      Serial.printf("[Time] No NTP, no PCF8563 — compile time fallback set: %lu (NOT marked as synced — will keep retrying NTP)\n",
                    (uint32_t)tv.tv_sec);
    }
  }

  rtcElapsedSec    = 0;
  rtcLastMqttSend  = 0;
  rtcLoggingActive = true;
  prefs.begin("tempu03ack", false);   // F33: persist so a future reset can auto-resume
  prefs.putBool("logging_active", true);
  prefs.end();
  doSensorReading();
  turnDisplayOn();
  u8g2.clearBuffer(); u8g2.setFont(u8g2_font_6x10_tf);
  char buf[32];
  snprintf(buf, sizeof(buf), "L:%lus S:%lus", config.interval, config.wifi_interval);
  u8g2.drawStr(4, 22, "Logging Started");
  u8g2.drawStr(4, 40, buf);
  if (timeSyncFailed) {
    // F30: visible field warning — records logged now use compile-time
    // fallback until the next successful NTP sync corrects the clock.
    u8g2.drawStr(4, 56, "TIME NOT SYNCED!");
    u8g2.sendBuffer(); delay(2500);
  } else {
    // F57: distinguish "real NTP time" from "real PCF8563 time" from
    // plain WiFi-off status, so it's clear in the field which clock
    // source is currently backing the logged timestamps.
    u8g2.drawStr(4, 56, rtcUsingExternalRtc ? "RTC: PCF8563" :
                        (rtcWifiEnabled ? "WiFi: ON" : "WiFi: OFF"));
    u8g2.sendBuffer(); delay(1500);
  }
  goToDeepSleep(0);
}

void stopLogging() {
  rtcLoggingActive = false;
  prefs.begin("tempu03ack", false);   // F33: persist so a future reset stays idle
  prefs.putBool("logging_active", false);
  prefs.end();
  u8g2.clearBuffer(); u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(43, 30, "Logging");
  u8g2.drawStr(43, 44, "Stopped");
  u8g2.sendBuffer(); delay(600);
}

// =============================================================
// SENSOR READ + STORE
// F24: checkRTDAlarms() called after reading RTD values
// =============================================================
void doSensorReading() {
  sht4x.setPrecision(SHT4X_HIGH_PRECISION);
  sensors_event_t hev, tev;
  bool ok = sht4x.getEvent(&hev, &tev);

  float t = 0, h = 0;
  if (ok) { t = tev.temperature; h = constrain(hev.relative_humidity, 0.0f, 100.0f); }
  float r1 = 0, r2 = 0;
  readRTDSensors(r1, r2);

  // F24: Check RTD alarm thresholds after every sensor read
  checkRTDAlarms(r1, r2);

  if (rtcRecordCount >= MAX_RECORDS) trimFIFO();

  Record r;
  r.record_id = rtcNextRecordId++;
  r.timestamp = (uint32_t)getCurrentAbsoluteTime();
  r.temp  = (int16_t)round(t  * 10.0f);
  r.hum   = (int16_t)round(h  * 10.0f);
  r.t1  = (int16_t)round(r1 * 10.0f);
  r.t2  = (int16_t)round(r2 * 10.0f);

  File f = LittleFS.open(DATA_FILE, "a");
  if (f) {
    size_t written = f.write((const uint8_t *)&r, sizeof(Record));
    f.close();
    if (written == sizeof(Record)) {
      rtcRecordCount++;
      rtcLastLogEpoch = r.timestamp;
      Serial.printf("[LOG] #%lu  t=%.1f h=%.1f r1=%.1f r2=%.1f  ts=%lu  alarm=0x%02X  unsent=%lu\n",
                    r.record_id, t, h, r1, r2, r.timestamp, rtcAlarmFlags, countUnsentRecords());
    } else {
      rtcNextRecordId--;
      Serial.printf("[LOG] WRITE FAILED #%lu written=%u expected=%u\n",
                    r.record_id, written, sizeof(Record));
    }
  } else {
    rtcNextRecordId--;
    Serial.println("[LOG] Cannot open data file!");
  }

  rtcElapsedSec += config.interval;
}

// =============================================================
// F24 + F25: RTD ALARM CHECK
//
// Called after every sensor read with the fresh r1, r2 values.
// Limits only checked when RTD is enabled, reading valid (>-900),
// and limits are configured (not 0/0 which means disabled).
//
// F25: Tracks rtcAlarmBuzzCount across sleep cycles.
//   - Each wake where alarm is active increments count by 1.
//   - Buzzer fires if count < alarm_max_count (or max_count == 0 = unlimited).
//   - When sensor returns to normal: rtcAlarmBuzzCount resets to 0.
//   - Next excursion gets a fresh count from 0.
// =============================================================
void checkRTDAlarms(float r1, float r2) {
  uint8_t newFlags = 0;

  // F41: isValidRTD() guards against a disconnected/faulty RTD (which can
  // read wildly implausible values like -242C without ever setting the
  // MAX31865's own fault bit) triggering a false alarm.
  if (config.t1_en && r1 > -900.0f && isValidRTD(r1) &&
      !(config.t1_low == 0.0f && config.t1_high == 0.0f)) {
    if (r1 < config.t1_low)  newFlags |= ALARM_T1_LOW;
    if (r1 > config.t1_high) newFlags |= ALARM_T1_HIGH;
  }

  if (config.t2_en && r2 > -900.0f && isValidRTD(r2) &&
      !(config.t2_low == 0.0f && config.t2_high == 0.0f)) {
    if (r2 < config.t2_low)  newFlags |= ALARM_T2_LOW;
    if (r2 > config.t2_high) newFlags |= ALARM_T2_HIGH;
  }

  // ── Detect newly triggered alarms ────────────────────────
  if (newFlags & ~rtcAlarmFlags) {
    if ((newFlags & ALARM_T1_LOW)  && !(rtcAlarmFlags & ALARM_T1_LOW))
      Serial.printf("[ALARM] T1 LOW:  %.1f < %.1f\n", r1, config.t1_low);
    if ((newFlags & ALARM_T1_HIGH) && !(rtcAlarmFlags & ALARM_T1_HIGH))
      Serial.printf("[ALARM] T1 HIGH: %.1f > %.1f\n", r1, config.t1_high);
    if ((newFlags & ALARM_T2_LOW)  && !(rtcAlarmFlags & ALARM_T2_LOW))
      Serial.printf("[ALARM] T2 LOW:  %.1f < %.1f\n", r2, config.t2_low);
    if ((newFlags & ALARM_T2_HIGH) && !(rtcAlarmFlags & ALARM_T2_HIGH))
      Serial.printf("[ALARM] T2 HIGH: %.1f > %.1f\n", r2, config.t2_high);
  }

  // ── Detect alarm cleared (sensor back in range) ───────────
  // Reset buzz count so the next excursion starts fresh
  if (rtcAlarmFlags != 0 && newFlags == 0) {
    Serial.printf("[ALARM] Cleared. Was=0x%02X  buzzCount=%u → reset\n",
                  rtcAlarmFlags, rtcAlarmBuzzCount);
    rtcAlarmBuzzCount = 0;
  }

  rtcAlarmFlags = newFlags;

  // ── Sound buzzer if alarm active and count not exhausted ──
  if (rtcAlarmFlags) {
    // alarm_max_count == 0 means unlimited
    bool countOk = (config.alarm_max_count == 0) ||
                   (rtcAlarmBuzzCount < config.alarm_max_count);
    if (countOk) {
      rtcAlarmBuzzCount++;
      uint32_t buzzSec = (config.alarm_buzz_sec > 0) ? config.alarm_buzz_sec : 3;
      Serial.printf("[ALARM] Buzzing %lus (event %u/%u)  flags=0x%02X\n",
                    buzzSec, rtcAlarmBuzzCount,
                    config.alarm_max_count == 0 ? 999 : config.alarm_max_count,
                    rtcAlarmFlags);
      buzzAlarmDuration(buzzSec);

      // F29: If button was pressed during buzz, show display immediately.
      // Wait for button release first to avoid double-triggering button logic.
      if (buzzInterrupted) {
        while (digitalRead(PIN_BUTTON) == LOW) delay(10);  // wait for release
        delay(DEBOUNCE_MS);
        turnDisplayOn();
        displayMode = 3;  // go directly to Alarm Status screen
        updateDisplay();
        resetIdleTimer();
        Serial.println("[BUZZ] Display shown after button interrupt");
      }
    } else {
      Serial.printf("[ALARM] Max count reached (%u/%u) — silent\n",
                    rtcAlarmBuzzCount, config.alarm_max_count);
    }
  }
}

// =============================================================
// F25+F27+F29: BUZZER — run for `seconds` duration with PWM tone
//
// Uses LEDC 2700Hz square wave instead of DC HIGH.
// PWM resonates the buzzer diaphragm — significantly louder.
// Pattern: 200ms ON / 200ms OFF repeating until time is up.
//
// F29 BUTTON INTERRUPT FIX:
// Old code was a blocking loop — button presses during buzz were
// completely ignored, making device appear frozen/stuck.
// Fix: check PIN_BUTTON inside every 10ms delay tick.
// If button is pressed during buzz → stop buzzer immediately
// and set a flag so caller knows to show the display.
// This means user can always wake the screen by pressing button
// even while alarm is sounding.
// =============================================================
bool buzzInterrupted = false;  // set true if button pressed during buzz

void buzzAlarmDuration(uint32_t seconds) {
  buzzInterrupted = false;
  unsigned long endMs = millis() + (unsigned long)seconds * 1000UL;

  while (millis() < endMs) {
    // ON phase
    ledcWrite(PIN_BUZZER, BUZZER_DUTY);
    unsigned long onEnd = millis() + 200;
    while (millis() < onEnd && millis() < endMs) {
      delay(10);
      if (digitalRead(PIN_BUTTON) == LOW) {
        ledcWrite(PIN_BUZZER, 0);
        buzzInterrupted = true;
        Serial.println("[BUZZ] Interrupted by button press");
        return;
      }
    }
    // OFF phase
    ledcWrite(PIN_BUZZER, 0);
    unsigned long offEnd = millis() + 200;
    while (millis() < offEnd && millis() < endMs) {
      delay(10);
      if (digitalRead(PIN_BUTTON) == LOW) {
        buzzInterrupted = true;
        Serial.println("[BUZZ] Interrupted by button press");
        return;
      }
    }
  }
  ledcWrite(PIN_BUZZER, 0);  // guaranteed off
}

// =============================================================
// FIFO TRIM
// =============================================================
void trimFIFO() {
  File f = LittleFS.open(DATA_FILE, "r");
  if (!f) return;
  uint32_t total = f.size() / sizeof(Record);
  if (FIFO_TRIM >= total) {
    f.close(); LittleFS.remove(DATA_FILE);
    rtcRecordCount = 0; rtcFirstRecordId = rtcNextRecordId;
    return;
  }
  File tmp = LittleFS.open("/data_tmp.bin", "w");
  if (!tmp) { f.close(); return; }
  f.seek(FIFO_TRIM * sizeof(Record));
  Record r; uint32_t kept = 0;
  while (f.read((uint8_t *)&r, sizeof(Record)) == sizeof(Record)) {
    tmp.write((const uint8_t *)&r, sizeof(Record));
    if (kept == 0) rtcFirstRecordId = r.record_id;
    kept++;
  }
  f.close(); tmp.close();
  LittleFS.remove(DATA_FILE);
  LittleFS.rename("/data_tmp.bin", DATA_FILE);
  rtcRecordCount = kept;
  Serial.printf("[FIFO] Trimmed. Kept %lu records.\n", kept);
}

// =============================================================
// RTD
// =============================================================
void readRTDSensors(float &r1, float &r2) {
  r1 = r2 = 0;
  if (config.t1_en) {
    max1.readRTD();
    r1 = max1.temperature(RNOMINAL, RREF) + config.t1_offset;
    t1Fault = max1.readFault();
    if (t1Fault) { max1.clearFault(); r1 = -999.0f; }
  }
  if (config.t2_en) {
    max2.readRTD();
    r2 = max2.temperature(RNOMINAL, RREF) + config.t2_offset;
    t2Fault = max2.readFault();
    if (t2Fault) { max2.clearFault(); r2 = -999.0f; }
  }
}

// =============================================================
// COUNT UNSENT
// =============================================================
uint32_t countUnsentRecords() {
  if (rtcNextRecordId <= rtcLastAckId + 1) return 0;
  return (rtcNextRecordId - 1) - rtcLastAckId;
}

uint32_t getLastRecordTimestamp() {
  if (rtcLastLogEpoch > 0) return rtcLastLogEpoch;
  File f = LittleFS.open(DATA_FILE, "r");
  if (!f || f.size() < sizeof(Record)) { if (f) f.close(); return 0; }
  f.seek(f.size() - sizeof(Record));
  Record r;
  if (f.read((uint8_t *)&r, sizeof(Record)) == sizeof(Record)) { f.close(); return r.timestamp; }
  f.close(); return 0;
}

// =============================================================
// PUBLISH BATCH
// F58: localtime() -> safeFormatLocalTime() (localtime_r-based)
// =============================================================
bool publishBatch() {
  File f = LittleFS.open(DATA_FILE, "r");
  if (!f || f.size() == 0) { if (f) f.close(); return true; }

  uint32_t total = f.size() / sizeof(Record);
  bool foundUnsent = false;
  uint32_t startOffset = 0;
  Record r;

  for (uint32_t i = 0; i < total; i++) {
    f.seek(i * sizeof(Record));
    if (f.read((uint8_t *)&r, sizeof(Record)) != sizeof(Record)) break;
    if (r.record_id > rtcLastAckId) { startOffset = i * sizeof(Record); foundUnsent = true; break; }
  }

  if (!foundUnsent) {
    f.close();
    Serial.printf("[MQTT] All ACK'd (ack_id=%lu)\n", rtcLastAckId);
    return true;
  }

  uint32_t unsentTotal = total - (startOffset / sizeof(Record));
  Serial.printf("[MQTT] Sending %lu unsent records (ack_id=%lu)\n", unsentTotal, rtcLastAckId);

  f.seek(startOffset);
  float battPct = readBatteryPercent();
  const uint8_t CHUNK = 15;
  uint32_t sent = 0;
  bool allOk = true;

  while (f.available() >= (int)sizeof(Record) && allOk) {
    char sendTime[24];
    time_t now = getCurrentAbsoluteTime();
    safeFormatLocalTime(now, "%Y-%m-%d %H:%M:%S", sendTime, sizeof(sendTime));

    String json = "{";
    json += "\"device_id\":\"" + String(DEVICE_ID) + "\",";
    json += "\"send_time\":\"" + String(sendTime) + "\",";
    json += "\"ssid\":\"" + connectedSSID + "\",";
    json += "\"time_synced\":" + String(rtcTimeSynced ? "true" : "false") + ",";
    json += "\"last_ack_id\":" + String(rtcLastAckId) + ",";
    json += "\"records\":[";

    uint8_t count = 0; bool firstRec = true;
    while (count < CHUNK && f.read((uint8_t *)&r, sizeof(Record)) == sizeof(Record)) {
      if (r.record_id <= rtcLastAckId) continue;
      char ts[24];
      safeFormatLocalTime((time_t)r.timestamp, "%Y-%m-%d %H:%M:%S", ts, sizeof(ts));
      if (!firstRec) json += ",";
      json += "{";
      json += "\"record_id\":"   + String(r.record_id)       + ",";
      json += "\"timestamp\":\"" + String(ts)                + "\",";
      json += "\"temperature\":" + String(r.temp / 10.0f, 1) + ",";
      json += "\"humidity\":"    + String(r.hum  / 10.0f, 1) + ",";
      json += "\"t1\":"        + String(r.t1 / 10.0f, 1) + ",";
      json += "\"t2\":"        + String(r.t2 / 10.0f, 1) + ",";
      json += "\"battery_pct\":" + String(battPct, 1)        + ",";
      json += "\"ssid\":\""      + connectedSSID              + "\"";
      json += "}";
      firstRec = false; count++; sent++;
    }
    if (count == 0) break;
    json += "]}";

    bool pubOk = mqtt.publish(topicTelemetry.c_str(), json.c_str(), false);
    Serial.printf("[MQTT] Chunk %s  bytes=%d\n", pubOk ? "OK" : "FAIL", json.length());
    if (!pubOk) allOk = false;
    mqtt.loop(); delay(200);
  }

  f.close();
  Serial.printf("[MQTT] Sent %lu records. allOk=%s\n", sent, allOk ? "yes" : "no");
  return allOk;
}

// =============================================================
// AUTO SEND (timer wake)
// =============================================================
bool sendMqttReport() {
  resetIdleTimer();
  bool wasOn = displayOn;

  if (wasOn) showOLEDMessage("Connecting...", "WiFi...");
  if (!connectWiFi()) {
    if (wasOn) { showOLEDMessage("Offline", "Will retry later"); delay(800); }
    return false;
  }

  syncNTPTime(true);  // always silent

  if (wasOn) showOLEDMessage("WiFi OK", "Server...");
  if (!connectMQTT()) {
    if (wasOn) { showOLEDMessage("Send Failed", "Will retry"); delay(800); }
   
    disconnectWiFi();
    return false;
  }

  if (wasOn) showOLEDMessage("Connected", "Syncing...");
  unsigned long ws = millis();
  while (millis() - ws < CONFIG_WINDOW_MS) { mqtt.loop(); delay(100); }

  uint32_t unsent = countUnsentRecords();
  char buf[32];
  snprintf(buf, sizeof(buf), "%lu unsent", unsent);
  if (wasOn) showOLEDMessage("Uploading...", buf);

  ackReceived = false; ackIdRecv = 0;
  bool publishOk = publishBatch();

  if (publishOk && unsent > 0) {
    uint32_t prevAckId = rtcLastAckId;
    ws = millis();
    while (millis() - ws < ACK_WAIT_MS) {
      mqtt.loop();
      if (ackReceived) break;
      delay(50);
    }
    if (!ackReceived) {
      Serial.println("[ACK] Timeout"); publishOk = false;
    } else if (rtcLastAckId <= prevAckId) {
      Serial.printf("[ACK] Stale — ack_id unchanged at %lu\n", rtcLastAckId); publishOk = false;
    } else {
      Serial.printf("[ACK] Done  ack_id=%lu\n", rtcLastAckId);
    }
  }

  // F20: NTP re-sync after ACK
  if (publishOk) {
    Serial.println("[NTP] Post-ACK re-sync...");
    syncNTPTime(true);
  }

  snprintf(buf, sizeof(buf), "ACK:#%lu", rtcLastAckId);
  if (wasOn) { showOLEDMessage(publishOk ? "Upload Done" : "Will Retry", buf); delay(1200); }

  if (pendingWifiUpdate) {
    Serial.println("[WiFi] Applying pending WiFi update after MQTT session complete...");
    disconnectWiFi();
    applyWiFiUpdate();
    return publishOk;
  }

  disconnectWiFi();
  return publishOk;
}

// =============================================================
// MANUAL SEND (long press)
// =============================================================
void enterMqttSendingMode() {
  if (!rtcWifiEnabled) {
    showOLEDMessage("WiFi OFF", "Double press ON");
    delay(2000); return;
  }
  resetIdleTimer();
  showOLEDMessage("Send to Server", "Connecting...");
  if (!connectWiFi()) { showOLEDMessage("WiFi Failed", "No network"); delay(2000); return; }
  syncNTPTime(true);
  showOLEDMessage("Send to Server", "Server...");
  if (!connectMQTT()) {
    showOLEDMessage("Send Failed", "Check broker");
    disconnectWiFi(); delay(2000); return;
  }
  showOLEDMessage("Connected", "Checking...");
  unsigned long ws = millis();
  while (millis() - ws < CONFIG_WINDOW_MS) { mqtt.loop(); delay(100); }

  uint32_t unsent = countUnsentRecords();
  char buf[32];
  snprintf(buf, sizeof(buf), "%lu unsent", unsent);
  showOLEDMessage("Uploading...", buf);

  ackReceived = false; ackIdRecv = 0;
  bool ok = publishBatch();
  if (ok && unsent > 0) {
    ws = millis();
    while (millis() - ws < ACK_WAIT_MS) {
      mqtt.loop();
      if (ackReceived) break;
      delay(50);
    }
    if (!ackReceived) { Serial.println("[Manual] ACK timeout"); ok = false; }
  }

  if (ok) { Serial.println("[NTP] Post-ACK re-sync (manual)..."); syncNTPTime(true); }

  snprintf(buf, sizeof(buf), "ACK:#%lu", rtcLastAckId);
  showOLEDMessage(ok ? "Done!" : "Partial/Retry", buf);
  delay(2000);
  disconnectWiFi();
}

// =============================================================
// OLED
// =============================================================
void showOLEDMessage(const char *l1, const char *l2) {
  turnDisplayOn(); resetIdleTimer();
  u8g2.clearBuffer(); u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(4, 28, l1);
  u8g2.drawStr(4, 45, l2);
  u8g2.sendBuffer();
}

// F50+F52: BOOT LOGO — curtain-wipe reveal, like theater curtains pulling
// apart. The logo is drawn in full every frame; two black "curtains"
// (drawn in erase mode, setDrawColor(0)) start meeting at screen-center
// and shrink outward each frame, so the reveal always starts from the
// middle and expands toward the edges. Triggered from inside
// turnDisplayOn() itself (see below) — does not call turnDisplayOn()
// itself to avoid recursion.
// F56: F52's live-drawn "DATA LOGGERS" text + side lines REMOVED per
// request — only the exact bitmap provided is shown now, nothing added by
// code on top of it. Centered vertically as a single block.
// F60: LOGO SHRUNK + SKIPPABLE — root fix for "response late-late lagta hai"
// and "button dabane ke baad screen stuck ho jaati hai" complaints.
// OLD version blocked for 16*45 + 600 = ~1320ms on EVERY wake, and during
// that entire window no button press was polled at all — any press made
// in that gap was silently dropped. Frustrated re-presses that landed
// right after the animation finished then got misread as a DOUBLE press
// (toggling WiFi mode, which itself shows a message and blocks for another
// 1.5s) — that combo is exactly what looked like the screen "getting
// stuck". Fix: animation now (a) checks the button every single frame and
// aborts immediately if it's held/pressed — a real press should never
// queue up behind a decorative animation — and (b) is roughly 5x shorter
// even when it does play out fully (8 frames @ 20ms + 100ms = ~260ms vs
// ~1320ms before).
void showBootLogo() {
  resetIdleTimer();
  const uint8_t totalFrames = 8;      // was 16
  const uint8_t logoY = (64 - PRITHVI_LOGO_H) / 2;
  for (uint8_t frame = 0; frame <= totalFrames; frame++) {
    if (digitalRead(PIN_BUTTON) == LOW) break;  // F60: real press always wins
    uint8_t reveal = (uint8_t)((uint16_t)64 * frame / totalFrames);
    u8g2.clearBuffer();
    u8g2.drawXBMP(0, logoY, PRITHVI_LOGO_W, PRITHVI_LOGO_H, prithvi_logo_bits);
    u8g2.setDrawColor(0);
    u8g2.drawBox(0, 0, 64 - reveal, 64);
    u8g2.drawBox(64 + reveal, 0, 64 - reveal, 64);
    u8g2.setDrawColor(1);
    u8g2.sendBuffer();
    delay(20);            // was 45
  }
  delay(100);              // was 600
}

// =============================================================
// TIME UTILITIES
// =============================================================
void parseCompileTime() {
  const char *months[] = {"Jan","Feb","Mar","Apr","May","Jun",
                          "Jul","Aug","Sep","Oct","Nov","Dec"};
  char mstr[4];
  sscanf(__DATE__, "%3s %d %d", mstr, &compileDay, &compileYear);
  for (int i = 0; i < 12; i++)
    if (!strncmp(mstr, months[i], 3)) { compileMonth = i + 1; break; }
  sscanf(__TIME__, "%d:%d:%d", &compileHour, &compileMinute, &compileSecond);
}

time_t compileToEpoch() {
  struct tm t = {0};
  t.tm_year = compileYear - 1900; t.tm_mon = compileMonth - 1;
  t.tm_mday = compileDay;         t.tm_hour = compileHour;
  t.tm_min  = compileMinute;      t.tm_sec  = compileSecond;
  t.tm_isdst = -1;
  return mktime(&t);
}

// F57: getCurrentAbsoluteTime() now has a 3-tier priority instead of 2 —
// NTP-fresh ESP32 clock, then PCF8563 (survives power cuts), then
// compile-time + elapsed as the final fallback.
time_t getCurrentAbsoluteTime() {
  if (rtcTimeSynced) {
    time_t now = time(NULL);
    if ((uint32_t)now > 1700000000UL) return now;
  }
  time_t pcfEpoch;
  if (readExternalRTC(pcfEpoch)) {
    return pcfEpoch;
  }
  return compileToEpoch() + rtcElapsedSec;
}

// F58: now goes through safeFormatLocalTime() (localtime_r-based) instead
// of raw localtime() + manual null check.
void formatTimeFromEpoch(char *out, size_t len, time_t epoch) {
  struct tm ti;
  if (!safeLocalTime(epoch, ti)) { snprintf(out, len, "--"); return; }
  snprintf(out, len, "%02d-%02d-%02d %02d:%02d",
           ti.tm_mday, ti.tm_mon+1, ti.tm_year % 100, ti.tm_hour, ti.tm_min);
}

void formatEstimatedTime(char *out, size_t len) {
  formatTimeFromEpoch(out, len, getCurrentAbsoluteTime());
}

// =============================================================
// DISPLAY
// =============================================================
// F50: showBootLogo() now fires from HERE — the single place every
// off->on transition passes through, regardless of which context calls
// it (cold boot into config mode, button-wake during logging, manual
// start, auto-resume, etc). This guarantees the logo plays every time the
// screen turns on from off, not just the first time.
void turnDisplayOn()  { if (!displayOn)  { u8g2.setPowerSave(0); displayOn = true; showBootLogo(); } }
void turnDisplayOff() { if (displayOn)   { u8g2.setPowerSave(1); displayOn = false; } }
void resetIdleTimer() { lastActivity = millis(); }

void updateDisplay() {
  if (!displayOn) return;
  if      (displayMode == 0) drawDataScreen();
  else if (displayMode == 1) drawConfigScreen();
  else if (displayMode == 2) drawLocationScreen();
  else if (displayMode == 3) drawAlarmStatusScreen();
  else                        drawBuzzerConfigScreen();
}

// F35+F51: filled play triangle (was outline-only three-line drawing
// before) — drawTriangle() is a solid/filled primitive in u8g2. F51: made
// noticeably bigger per request (was 5x6px, now 9x11px).
void drawPlayIcon(uint8_t x, uint8_t y) {
  u8g2.drawTriangle(x, y, x, y+11, x+9, y+5);
}

// F53: cellular-style signal bars — 4 bars of increasing height, bottom-
// aligned, like a mobile network signal indicator. Filled when connected,
// hollow outline when disabled. x = left edge of the first bar, y = the
// common baseline (bottom) all bars sit on.
// `small` kept for API compatibility (unused — bars are already compact).
void drawWifiIcon(uint8_t x, uint8_t y, uint8_t status, bool small) {
  (void)small;
  bool filled    = (status == 1);
  bool showCross = (status == 2 || status == 3);
  const uint8_t barHeights[4] = {2, 3, 5, 6};
  const uint8_t barW = 2, gap = 1;
  for (uint8_t i = 0; i < 4; i++) {
    uint8_t bx = x + i * (barW + gap);
    uint8_t bh = barHeights[i];
    uint8_t by = y - bh;
    if (filled) u8g2.drawBox(bx, by, barW, bh);
    else        u8g2.drawFrame(bx, by, barW, bh);
  }
  if (showCross) {
    uint8_t iconW = 4 * (barW + gap) - gap;
    u8g2.drawLine(x, y - 6, x + iconW, y);
    u8g2.drawLine(x, y, x + iconW, y - 6);
  }
}
// F51: scaled up to match the bigger play icon (was two 2x6 boxes).
void drawPauseIcon(uint8_t x, uint8_t y) {
  u8g2.drawBox(x,   y, 3, 11);
  u8g2.drawBox(x+5, y, 3, 11);
}

// F41: any RTD reading outside the physical PT100 range (-200C to 850C per
// IEC 60751) is treated as invalid/disconnected — not a real temperature.
// The MAX31865's own fault detection (readFault()) doesn't reliably catch
// every open-circuit condition with the thresholds this firmware uses
// (0x0000-0x7FFF, effectively disabling threshold-based fault checks), so
// a disconnected/faulty RTD can compute a wildly implausible value (like
// -242C, which is nonsense for a PT100) without ever setting the fault bit.
bool isValidRTD(float r) {
  return (r >= -200.0f && r <= 850.0f);
}

// F41: draws an RTD reading with auto-shrinking font — helvB18 (large) for
// short strings that fit the available half-width, falling back to helvB12
// (smaller) for longer ones (4-digit readings like "293.5", or negative
// readings like "-99.5") so nothing ever clips or runs into the other
// channel's reading. Returns true if the small font was used, so the
// caller can adjust the degree-symbol position to match.
bool drawRtdReading(uint8_t x, const char *buf, uint8_t maxWidth) {
  u8g2.setFont(u8g2_font_helvB18_tn);
  bool small = (u8g2.getStrWidth(buf) > maxWidth);
  if (small) u8g2.setFont(u8g2_font_helvB12_tn);
  u8g2.drawStr(x, small ? 42 : 46, buf);
  return small;
}

// =============================================================
// DATA SCREEN  128x64px
// F59: footer split into two lines — Log: (last record written) and
// Snt: (last record the server ACK'd) — instead of one combined line, so
// "logging fine" vs "server actually has this data" can't be confused.
// F58: uses safeFormatLocalTime() (localtime_r-based) instead of raw
// localtime() + manual null check.
// =============================================================
void drawDataScreen(float t, float h, float r1, float r2,
                    uint32_t recs, float batt, bool logging, uint32_t unsent) {
  u8g2.clearBuffer();
  char buf[24];

  // ── Row 1: status bar ──────────────────────────────────────
  if (logging) drawPlayIcon(2, 3);
  else         drawPauseIcon(2, 3);

  // F49: WiFi icon moved to top-right, next to the battery — matching the
  // reference image (previously it sat top-left next to the play icon).
  uint8_t wifiIconStatus = rtcWifiEnabled ? rtcWifiStatus : 0;
  drawWifiIcon(78, 11, wifiIconStatus);
  u8g2.setFont(u8g2_font_5x7_tf);
  snprintf(buf, sizeof(buf), "%.0f%%", batt);
  int bw = u8g2.getStrWidth(buf);
  u8g2.drawStr(112 - bw, 9, buf);
  u8g2.drawFrame(114, 2, 12, 7); u8g2.drawBox(126, 4, 2, 3);
  uint8_t fill = 1;
  if      (batt >= 80) fill = 10;
  else if (batt >= 50) fill = 7;
  else if (batt >= 20) fill = 4;
  if (fill > 1) u8g2.drawBox(115, 3, fill, 5);

  // ── Row 2: T1 / T2 labels + FIXED-position degree symbol ──
  // F46: the °C indicator is now a fixed per-column unit label — always in
  // the same spot next to "T1"/"T2", independent of the number's width or
  // font size below it. This is simpler and more robust than the old
  // approach (recomputing position from getStrWidth() every time), and
  // matches the reference layout where ° sits up by the labels, not
  // attached to the digits. F49: circle radius shrunk 2 -> 1 per request.
  u8g2.setFont(u8g2_font_5x7_tf);
  u8g2.drawStr(4, 24, "T1");
  u8g2.drawCircle(46, 20, 1);
  u8g2.drawStr(52, 24, "C");

  u8g2.drawStr(70, 24, "T2");
  u8g2.drawCircle(112, 20, 1);
  u8g2.drawStr(118, 24, "C");

  // ── Row 3: big readings (F41: N/A + auto-shrink font still apply) ──
  if (config.t1_en && r1 > -900.0f && isValidRTD(r1))
    snprintf(buf, sizeof(buf), "%.1f", r1);
  else
    snprintf(buf, sizeof(buf), "N/A");
  drawRtdReading(4, buf, 46);

  if (config.t2_en && r2 > -900.0f && isValidRTD(r2))
    snprintf(buf, sizeof(buf), "%.1f", r2);
  else
    snprintf(buf, sizeof(buf), "N/A");
  drawRtdReading(70, buf, 46);

  // ── Row 4: footer — F61: DD-MMM-YYYY HH:MM (full year added back per
  // request). "Log:"/"Snt:" shortened to "L:"/"S:" to make room for the
  // extra "-YYYY" without running off the 128px-wide screen.
  u8g2.setFont(u8g2_font_5x7_tf);
  {
    char logBuf[24], sntBuf[24];
    uint32_t lastLogTs = getLastRecordTimestamp();
    if (lastLogTs > 0) safeFormatLocalTime((time_t)lastLogTs, "%d-%b-%Y %H:%M", logBuf, sizeof(logBuf));
    else                strcpy(logBuf, "--");

    if (rtcLastAckEpoch > 0) safeFormatLocalTime((time_t)rtcLastAckEpoch, "%d-%b-%Y %H:%M", sntBuf, sizeof(sntBuf));
    else                     strcpy(sntBuf, "--");

    // F62: strftime's %b gives mixed-case ("Jul"), not ALL CAPS. Uppercase
    // the whole formatted string in place — safe here since digits/dashes/
    // colon are unaffected by toupper(), only the letters (month name)
    // actually change.
    for (char *p = logBuf; *p; p++) *p = toupper((unsigned char)*p);
    for (char *p = sntBuf; *p; p++) *p = toupper((unsigned char)*p);

    char line1[30], line2[30];
    snprintf(line1, sizeof(line1), "L:%s", logBuf);
    snprintf(line2, sizeof(line2), "S:%s", sntBuf);
    u8g2.drawStr(2, 55, line1);
    u8g2.drawStr(2, 63, line2);
  }

  u8g2.sendBuffer();
}

void drawDataScreen() {
  float t=0, h=0, r1=0, r2=0;
  // F41: SHT4x not populated on this board — no longer polled here since
  // t,h were never actually used in this screen anyway (only the removed
  // Config-screen INT line used them).
  readRTDSensors(r1, r2);
  drawDataScreen(t, h, r1, r2, rtcRecordCount, readBatteryPercent(),
                 rtcLoggingActive, countUnsentRecords());
}

// =============================================================
// CONFIG SCREEN
// =============================================================
void drawConfigScreen() {
  u8g2.clearBuffer();
  char buf[40];
  u8g2.setFont(u8g2_font_6x10_tf);

  u8g2.drawStr(24, 10, "Device Config");
  u8g2.drawHLine(0, 13, 128);

  snprintf(buf, sizeof(buf), "Log:%lus   Send:%lus", config.interval, config.wifi_interval);
  u8g2.drawStr(4, 30, buf);

  snprintf(buf, sizeof(buf), "WiFi:%s   Recs:%lu",
           rtcWifiEnabled?"ON":"OFF", rtcRecordCount);
  u8g2.drawStr(4, 45, buf);

 snprintf(buf, sizeof(buf), "SSID:%s  Recs:%lu",
           strlen(rtcLastSSID) ? rtcLastSSID : "--", rtcRecordCount);
  u8g2.drawStr(4, 45, buf);

  u8g2.sendBuffer();
}

// =============================================================
// LOCATION / ASSET INFO SCREEN  128x64px (F39: redesigned)
// F28: SN shown at top (before Loc), alarm logic removed from here.
//      Alarm status is on dedicated Screen 3 (drawAlarmStatusScreen).
// =============================================================
void drawLocationScreen() {
  u8g2.clearBuffer();
  u8g2.setFont(u8g2_font_6x10_tf);
  char buf[40];

  u8g2.drawStr(30, 10, "Asset Info");
  u8g2.drawHLine(0, 13, 128);

  // SN first — always visible, never replaced by alarm
  snprintf(buf, sizeof(buf), "SN:  %.12s", DEVICE_ID);
  u8g2.drawStr(4, 23, buf);

  snprintf(buf, sizeof(buf), "Loc: %s",  locLocation.length() ? locLocation.c_str() : "--");
  u8g2.drawStr(4, 33, buf);

  snprintf(buf, sizeof(buf), "Hub: %s",  locHub.length()      ? locHub.c_str()      : "--");
  u8g2.drawStr(4, 43, buf);

  snprintf(buf, sizeof(buf), "Area:%s", locArea.length()     ? locArea.c_str()     : "--");
  u8g2.drawStr(4, 53, buf);

  snprintf(buf, sizeof(buf), "CFA: %s",  locCfa.length()      ? locCfa.c_str()      : "--");
  u8g2.drawStr(4, 63, buf);

  u8g2.sendBuffer();
}

// =============================================================
// SCREEN 3 — ALARM STATUS  128x64px (F39: redesigned)
// =============================================================
void drawAlarmStatusScreen() {
  u8g2.clearBuffer();
  u8g2.setFont(u8g2_font_6x10_tf);
  char buf[40];

  u8g2.drawStr(24, 10, "Alarm Status");
  u8g2.drawHLine(0, 13, 128);

  // T1 limits line
  if (config.t1_low == 0.0f && config.t1_high == 0.0f) {
    u8g2.drawStr(4, 25, "T1: not set");
  } else {
    snprintf(buf, sizeof(buf), "T1  L:%.1f  H:%.1f",
             config.t1_low, config.t1_high);
    u8g2.drawStr(4, 25, buf);
  }

  // T2 limits line
  if (config.t2_low == 0.0f && config.t2_high == 0.0f) {
    u8g2.drawStr(4, 36, "T2: not set");
  } else {
    snprintf(buf, sizeof(buf), "T2  L:%.1f  H:%.1f",
             config.t2_low, config.t2_high);
    u8g2.drawStr(4, 36, buf);
  }

  u8g2.drawHLine(0, 40, 128);

  // T1 status
  if (!config.t1_en) {
    u8g2.drawStr(4, 52, "T1: DISABLED");
  } else if (config.t1_low == 0.0f && config.t1_high == 0.0f) {
    u8g2.drawStr(4, 52, "T1: NO LIMITS");
  } else if (rtcAlarmFlags & ALARM_T1_HIGH) {
    u8g2.drawStr(4, 52, "T1: HIGH!");
  } else if (rtcAlarmFlags & ALARM_T1_LOW) {
    u8g2.drawStr(4, 52, "T1: LOW!");
  } else {
    u8g2.drawStr(4, 52, "T1: IN RANGE");
  }

  // T2 status
  if (!config.t2_en) {
    u8g2.drawStr(4, 63, "T2: DISABLED");
  } else if (config.t2_low == 0.0f && config.t2_high == 0.0f) {
    u8g2.drawStr(4, 63, "T2: NO LIMITS");
  } else if (rtcAlarmFlags & ALARM_T2_HIGH) {
    u8g2.drawStr(4, 63, "T2: HIGH!");
  } else if (rtcAlarmFlags & ALARM_T2_LOW) {
    u8g2.drawStr(4, 63, "T2: LOW!");
  } else {
    u8g2.drawStr(4, 63, "T2: IN RANGE");
  }

  u8g2.sendBuffer();
}

// =============================================================
// SCREEN 4 — BUZZER CONFIG  128x64px (F39: redesigned)
// =============================================================
void drawBuzzerConfigScreen() {
  u8g2.clearBuffer();
  u8g2.setFont(u8g2_font_6x10_tf);
  char buf[40];

  u8g2.drawStr(22, 10, "Buzzer Config");
  u8g2.drawHLine(0, 13, 128);

  // Buzz duration
  uint32_t buzzSec = (config.alarm_buzz_sec > 0) ? config.alarm_buzz_sec : 3;
  snprintf(buf, sizeof(buf), "Dur: %lus per alert", buzzSec);
  u8g2.drawStr(4, 26, buf);

  // Max count
  if (config.alarm_max_count == 0) {
    u8g2.drawStr(4, 38, "Max: unlimited");
  } else {
    snprintf(buf, sizeof(buf), "Max: %u times", config.alarm_max_count);
    u8g2.drawStr(4, 38, buf);
  }

  // Current buzz count for this excursion
  if (config.alarm_max_count == 0) {
    snprintf(buf, sizeof(buf), "Alert count: %u", rtcAlarmBuzzCount);
  } else {
    snprintf(buf, sizeof(buf), "Alert count: %u/%u", rtcAlarmBuzzCount, config.alarm_max_count);
  }
  u8g2.drawStr(4, 50, buf);

  // Alarm active indicator
  if (rtcAlarmFlags) {
    u8g2.drawStr(4, 62, "! ALARM ACTIVE");
  } else {
    u8g2.drawStr(4, 62, "All clear");
  }

  u8g2.sendBuffer();
}

// =============================================================
// BATTERY
// =============================================================
float readBatteryPercent() {
  uint32_t sum = 0;
  for (int i = 0; i < BATT_SAMPLES; i++) { sum += analogReadMilliVolts(PIN_BATT); delay(3); }
  float v_pin = (sum / BATT_SAMPLES) / 1000.0f;
  float v     = v_pin * BATT_DIVIDER;
  float pct;
  if      (v >= 4.10f) pct = 90.0f + ((v - 4.10f) / (BATT_V_MAX - 4.10f)) * 10.0f;
  else if (v >= 3.90f) pct = 70.0f + ((v - 3.90f) / 0.20f) * 20.0f;
  else if (v >= 3.70f) pct = 40.0f + ((v - 3.70f) / 0.20f) * 30.0f;
  else if (v >= 3.50f) pct = 15.0f + ((v - 3.50f) / 0.20f) * 25.0f;
  else if (v >= 3.20f) pct =  0.0f + ((v - 3.20f) / 0.30f) * 15.0f;
  else                 pct = 0.0f;
  pct = constrain(pct, 0.0f, 100.0f);
  Serial.printf("[BATT] pin=%.3fV  vbat=%.2fV  pct=%.1f%%\n", v_pin, v, pct);
  return pct;
}

// =============================================================
// SERIAL
// =============================================================
void handleSerial() {
  static String cmd;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') { processCommand(cmd); cmd = ""; }
    else if (c != '\r') cmd += c;
  }
}

void processCommand(const String &cmd) {
  if      (cmd == "GET_STATUS") sendStatus();
  else if (cmd == "CLEAR_DATA") { clearData(); Serial.println("OK"); }
  else if (cmd == "CLEAR_ACK") {
    prefs.begin("tempu03ack", false);
    prefs.putUInt("ack_id",    0);
    prefs.putUInt("ack_epoch", 0);
    prefs.putBool("time_synced", false);
    prefs.end();
    rtcLastAckId    = 0;
    rtcLastAckEpoch = 0;
    rtcTimeSynced   = false;
    Serial.printf("OK,ACK cleared. next_record_id=%lu preserved\n", rtcNextRecordId);
  }
  else if (cmd == "GET_ID")    Serial.printf("OK,%s\n", DEVICE_ID);
   else if (cmd == "GET_DATA") {
    sendDataBinary();
  }
    else if (cmd == "GET_MAC") {
    esp_wifi_start();
    WiFi.mode(WIFI_STA);
    String mac = WiFi.macAddress();
    WiFi.mode(WIFI_OFF);
    esp_wifi_stop();
    Serial.printf("OK,%s\n", mac.c_str());
  }
   else if (cmd == "GET_WIFI") {
    String s, p;
    loadWiFiCredentials(s, p);
    Serial.printf("OK,ssid=%s,pass=%s\n", s.c_str(), p.c_str());
  }
  else if (cmd == "SCAN_WIFI") {
    WiFi.disconnect(true);
    delay(200);
    WiFi.mode(WIFI_STA);
    delay(100);
    Serial.println("Scanning...");
    int n = WiFi.scanNetworks();
    if (n <= 0) {
      Serial.println("OK,0 networks found");
    } else {
      Serial.printf("OK,%d networks found:\n", n);
      for (int i = 0; i < n; i++) {
        Serial.printf("%2d: SSID=%-32s RSSI=%4ddBm CH=%2d %s\n",
                      i + 1, WiFi.SSID(i).c_str(), WiFi.RSSI(i), WiFi.channel(i),
                      (WiFi.encryptionType(i) == WIFI_AUTH_OPEN) ? "OPEN" : "SECURED");
      }
    }
    WiFi.scanDelete();
    WiFi.disconnect(true);
    WiFi.mode(WIFI_OFF);
    esp_wifi_stop();
  }
  else if (cmd == "SYNC_TIME") {
    if (connectWiFi()) { syncNTPTime(); disconnectWiFi(); Serial.println("OK"); }
    else Serial.println("ERR,no_wifi");
  }
  else if (cmd == "GET_TIME") {
    char buf[32]; formatEstimatedTime(buf, sizeof(buf));
    Serial.printf("OK,time=%s,ntp=%d,rtc_ext=%d,ack_id=%lu,wifi=%s,unsent=%lu\n",
                  buf, rtcTimeSynced, rtcUsingExternalRtc, rtcLastAckId,
                  rtcWifiEnabled?"ON":"OFF", countUnsentRecords());
  }
  else if (cmd == "STAY_AWAKE") {
    rtcStayAwake = true;
    Serial.println("OK,stay_awake=ON (device will not sleep — logging paused until STAY_AWAKE_OFF)");
  }
  else if (cmd == "STAY_AWAKE_OFF") {
    rtcStayAwake = false;
    Serial.println("OK,stay_awake=OFF (normal sleep/logging resumed)");
  }
  else if (cmd == "SEND_NOW")  enterMqttSendingMode();
  else if (cmd == "WIFI_ON")   { rtcWifiEnabled=true;  prefs.begin("tempu03ack",false); prefs.putBool("wifi_en",true);  prefs.end(); Serial.println("OK,WiFi ON"); }
  else if (cmd == "WIFI_OFF")  { rtcWifiEnabled=false; prefs.begin("tempu03ack",false); prefs.putBool("wifi_en",false); prefs.end(); Serial.println("OK,WiFi OFF"); }
  else if (cmd == "GET_RTC") {   // F57: read PCF8563 directly for field diagnostics
    if (!pcfRtcPresent) { Serial.println("ERR,pcf8563_not_found"); }
    else {
      time_t e;
      if (readExternalRTC(e)) {
        char buf[32]; safeFormatLocalTime(e, "%Y-%m-%d %H:%M:%S", buf, sizeof(buf));
        Serial.printf("OK,pcf8563_time=%s,epoch=%lu\n", buf, (uint32_t)e);
      } else {
        Serial.println("OK,pcf8563_lost_power_or_unset");
      }
    }
  }
  // F63: MANUAL TIME SET — for devices that are permanently offline (no
  // WiFi ever reachable) AND have no PCF8563 fitted, there was previously
  // no way to give the device a correct clock at all — it would sit on
  // the compile-time fallback forever. Usage: connect over USB once and
  // send "SET_TIME,<unix_epoch>" (epoch = seconds since 1970-01-01 UTC,
  // e.g. get one from https://www.unixtimestamp.com at the moment you
  // send it). This sets the ESP32's live clock immediately, marks it
  // "synced" (so getCurrentAbsoluteTime() trusts it right away, same
  // priority as an NTP sync), and — if a PCF8563 happens to be present —
  // also writes it there so it survives a future power cut.
  // CAVEAT: on a device with no PCF8563, this only lives in RTC memory —
  // a true power loss (not just deep sleep) will still wipe it and the
  // device will fall back to compile time again until SET_TIME is sent
  // once more. There's no way around that without either WiFi/NTP or a
  // battery-backed RTC; this command is a one-time/occasional manual
  // top-up for those constrained deployments, not a permanent fix.
  else if (cmd.startsWith("SET_TIME,")) {
    String arg = trimString(cmd.substring(9));
    if (arg.length() == 0 || !isdigit((unsigned char)arg[0])) {
      Serial.println("ERR,FORMAT: SET_TIME,<unix_epoch>  (e.g. SET_TIME,1751871420)");
    } else {
      uint32_t epoch = (uint32_t)strtoul(arg.c_str(), nullptr, 10);
      if (epoch < RTC_EPOCH_FLOOR) {
        Serial.printf("ERR,epoch_too_old — must be a real current unix timestamp (> %lu), got %lu\n",
                      (uint32_t)RTC_EPOCH_FLOOR, epoch);
      } else {
        struct timeval tv;
        tv.tv_sec  = (time_t)epoch;
        tv.tv_usec = 0;
        settimeofday(&tv, NULL);
        rtcTimeSynced       = true;   // trusted immediately, same as a real NTP sync
        rtcUsingExternalRtc = false;
        prefs.begin("tempu03ack", false);
        prefs.putBool("time_synced", true);
        prefs.end();
        writeExternalRTC((time_t)epoch);  // no-op if no PCF8563 fitted — harmless either way
        char buf[32];
        safeFormatLocalTime((time_t)epoch, "%Y-%m-%d %H:%M:%S", buf, sizeof(buf));
        Serial.printf("OK,time_set=%s,epoch=%lu\n", buf, epoch);
      }
    }
  }
  // F64: MANUAL RECORD_ID RECOVERY — after a full "Erase Flash: All Flash
  // Contents" reflash, LittleFS + Preferences/NVS are both wiped, so
  // rtcNextRecordId restarts at 1 (F17's normal restore logic has nothing
  // to restore from). The server, however, still has old rows for this
  // device_id at record_id 1, 2, 3... from before, and poller.js's dedup
  // (composite device_id + record_id, INSERT IGNORE) silently rejects the
  // new records as duplicates of the old ones — real new data gets lost
  // and never shows up, looking like nothing is being received at all.
  // NOTE: this is ONLY needed after a full erase. A normal "Upload"
  // (without erasing flash) preserves LittleFS/NVS and F17 already
  // restores the counter correctly on its own — no manual step needed.
  // Usage after an erase: check the server DB for this device
  // (SELECT MAX(record_id) FROM prithvi_readings WHERE device_id='...'),
  // then send SET_NEXT_ID,<that_max_plus_one> once over USB. Also resets
  // rtcLastAckId to keep the "unsent" count accurate (otherwise it would
  // show a large phantom unsent count with no actual records in the file
  // to back it).
  else if (cmd.startsWith("SET_NEXT_ID,")) {
    String arg = trimString(cmd.substring(12));
    if (arg.length() == 0 || !isdigit((unsigned char)arg[0])) {
      Serial.println("ERR,FORMAT: SET_NEXT_ID,<next_record_id>  (e.g. SET_NEXT_ID,4821 if server's highest is 4820)");
    } else {
      uint32_t newId = (uint32_t)strtoul(arg.c_str(), nullptr, 10);
      if (newId < 1) newId = 1;
      rtcNextRecordId  = newId;
      rtcLastAckId     = (newId > 1) ? (newId - 1) : 0;
      rtcFirstRecordId = newId;
      prefs.begin("tempu03ack", false);
      prefs.putUInt("next_record_id", rtcNextRecordId);
      prefs.putUInt("ack_id",         rtcLastAckId);
      prefs.end();
      Serial.printf("OK,next_record_id=%lu,ack_id=%lu,unsent=0\n", rtcNextRecordId, rtcLastAckId);
    }
  }
  else if (cmd.startsWith("SET_WIFI,")) {
    String args = cmd.substring(9);
    int c1 = args.indexOf(',');
    if (c1>0) { saveWiFiCredentials(trimString(args.substring(0,c1)), trimString(args.substring(c1+1))); Serial.println("OK"); }
    else Serial.println("ERR,FORMAT: SET_WIFI,ssid,pass");
  }
  else Serial.println("ERR,UNKNOWN");
}

String trimString(const String &s) {
  int st=0, en=s.length()-1;
  while (st<(int)s.length() && isspace(s[st])) st++;
  while (en>=st && isspace(s[en])) en--;
  return s.substring(st, en+1);
}

void sendStatus() {
  float t=0, h=0, r1=0, r2=0;
  sensors_event_t hev, tev;
  if (sht4x.getEvent(&hev, &tev)) { t = tev.temperature; h = hev.relative_humidity; }
  readRTDSensors(r1, r2);
  char ts[32]; formatEstimatedTime(ts, sizeof(ts));
  float batt = readBatteryPercent();

  Serial.println("========== PRITHVI STATUS ==========");

  // ── Device identity ──────────────────────────────────────
  Serial.printf("  Device ID    : %s\n", DEVICE_ID);
  Serial.printf("  Firmware     : v31 (PCF8563)\n");

  // ── Time ─────────────────────────────────────────────────
  Serial.printf("  Time (IST)   : %s\n", ts);
  Serial.printf("  NTP Synced   : %s\n", rtcTimeSynced ? "YES" : "NO");
  Serial.printf("  PCF8563      : %s%s\n",
                pcfRtcPresent ? "PRESENT" : "NOT FOUND",
                rtcUsingExternalRtc ? " (currently backing clock)" : "");

  // ── Logging config ───────────────────────────────────────
  Serial.println("  --- Logging Config ---");
  Serial.printf("  Log Interval : %lus  (L: on display)\n", config.interval);
  Serial.printf("  Send Interval: %lus  (S: on display)\n", config.wifi_interval);
  Serial.printf("  Logging      : %s\n", rtcLoggingActive ? "ACTIVE" : "STOPPED");
  Serial.printf("  WiFi Mode    : %s\n", rtcWifiEnabled ? "ON" : "OFF");
  Serial.printf("  WiFi Enable  : %s\n", config.wifi_enable ? "YES" : "NO");

  // ── Sensor readings ──────────────────────────────────────
  Serial.println("  --- Sensors ---");
  Serial.printf("  INT Temp     : %.1f C\n", t);
  Serial.printf("  INT Humidity : %.1f %%\n", h);
  Serial.printf("  T1 (t1)    : ");
  if (!config.t1_en)       Serial.println("DISABLED");
  else if (r1 < -900)        Serial.println("FAULT");
  else                       Serial.printf("%.1f C\n", r1);
  Serial.printf("  T2 (t2)    : ");
  if (!config.t2_en)       Serial.println("DISABLED");
  else if (r2 < -900)        Serial.println("FAULT");
  else                       Serial.printf("%.1f C\n", r2);
  Serial.printf("  Battery      : %.1f %%\n", batt);

  // ── RTD alarm thresholds ─────────────────────────────────
  Serial.println("  --- RTD Alarm Limits ---");
  if (config.t1_low == 0.0f && config.t1_high == 0.0f)
    Serial.println("  T1 Limits    : NOT SET (alarm disabled)");
  else
    Serial.printf("  T1 Limits    : LOW=%.1f C  HIGH=%.1f C\n",
                  config.t1_low, config.t1_high);
  if (config.t2_low == 0.0f && config.t2_high == 0.0f)
    Serial.println("  T2 Limits    : NOT SET (alarm disabled)");
  else
    Serial.printf("  T2 Limits    : LOW=%.1f C  HIGH=%.1f C\n",
                  config.t2_low, config.t2_high);
  Serial.printf("  t1 Offset  : %+.2f C\n", config.t1_offset);
  Serial.printf("  t2 Offset  : %+.2f C\n", config.t2_offset);

  // ── Alarm state ──────────────────────────────────────────
  Serial.println("  --- Alarm State ---");
  if (rtcAlarmFlags == 0) {
    Serial.println("  Alarm        : NONE (all clear)");
  } else {
    Serial.printf("  Alarm Flags  : 0x%02X", rtcAlarmFlags);
    if (rtcAlarmFlags & ALARM_T1_LOW)  Serial.print(" T1-LOW");
    if (rtcAlarmFlags & ALARM_T1_HIGH) Serial.print(" T1-HIGH");
    if (rtcAlarmFlags & ALARM_T2_LOW)  Serial.print(" T2-LOW");
    if (rtcAlarmFlags & ALARM_T2_HIGH) Serial.print(" T2-HIGH");
    Serial.println();
  }
  Serial.printf("  Buzz Count   : %u / %u  (0=unlimited)\n",
                rtcAlarmBuzzCount, config.alarm_max_count);
  Serial.printf("  Buzz Duration: %lus per event\n", config.alarm_buzz_sec);

  // ── Data records ─────────────────────────────────────────
  Serial.println("  --- Data Records ---");
  Serial.printf("  Total Records: %lu\n", rtcRecordCount);
  Serial.printf("  Unsent       : %lu\n", countUnsentRecords());
  Serial.printf("  Last ACK ID  : %lu\n", rtcLastAckId);
  Serial.printf("  Next Rec ID  : %lu\n", rtcNextRecordId);

  // ── Location labels ──────────────────────────────────────
  Serial.println("  --- Asset Info ---");
  Serial.printf("  Location     : %s\n", locLocation.length() ? locLocation.c_str() : "--");
  Serial.printf("  Hub          : %s\n", locHub.length()      ? locHub.c_str()      : "--");
  Serial.printf("  Area         : %s\n", locArea.length()     ? locArea.c_str()     : "--");
  Serial.printf("  CFA          : %s\n", locCfa.length()      ? locCfa.c_str()      : "--");
  Serial.printf("  ID           : %s\n", locId.length()       ? locId.c_str()       : "--");
  Serial.printf("  Serial (MAC) : %s\n", DEVICE_ID);

  Serial.println("=====================================");
}

void sendDataBinary() {
  Serial.write((uint8_t *)&config, sizeof(Config));
  File f = LittleFS.open(DATA_FILE, "r");
  if (f) {
    uint8_t buf[sizeof(Record)];
    while (f.read(buf, sizeof(Record)) == sizeof(Record)) Serial.write(buf, sizeof(Record));
    f.close();
  }
  uint32_t marker = 0xFFFFFFFF;
  Serial.write((uint8_t *)&marker, sizeof(marker));
}

void clearData() {
  prefs.begin("tempu03ack", false);
  prefs.putUInt("next_record_id", rtcNextRecordId);
  prefs.end();
  Serial.printf("[CLEAR] next_record_id=%lu saved.\n", rtcNextRecordId);
  LittleFS.remove(DATA_FILE);
  rtcRecordCount=0; rtcFirstRecordId=rtcNextRecordId; rtcLastLogEpoch=0;
}

// =============================================================
// PERSISTENCE
// F25: CONFIG_VER=5, alarm_buzz_sec + alarm_max_count in default struct
// =============================================================
void loadConfig() {
  prefs.begin("tempu03", false);
  if (prefs.getBytesLength("config") == sizeof(Config))
    prefs.getBytes("config", &config, sizeof(Config));
  else
    // Defaults: alarm thresholds 0/0 = disabled, buzz 3s, max 3 events
    config = { CONFIG_MAGIC, CONFIG_VER, 60, 0, 2.0f, 8.0f, 40.0f, 80.0f,
               1, 1, 1, 0, 60, 1, 1, 0.0f, 0.0f,
               0.0f, 0.0f, 0.0f, 0.0f,   // t1_low, t1_high, t2_low, t2_high
               3, 3,                       // alarm_buzz_sec=3, alarm_max_count=3
               {0} };
  prefs.end();
}
void saveConfig() {
  prefs.begin("tempu03", false);
  prefs.putBytes("config", &config, sizeof(Config));
  prefs.end();
}
void loadWiFiCredentials(String &s, String &p) {
  prefs.begin("tempu03wifi", true);
  s=prefs.getString("ssid",""); p=prefs.getString("pass","");
  prefs.end();
}
void saveWiFiCredentials(const String &s, const String &p) {
  prefs.begin("tempu03wifi", false);
  prefs.putString("ssid",s); prefs.putString("pass",p);
  prefs.end();
}
void loadLocationLabels() {
  prefs.begin("tempu03loc", true);
  locLocation = prefs.getString("loc",  "");
  locHub      = prefs.getString("hub",  "");
  locArea     = prefs.getString("area", "");
  locCfa      = prefs.getString("cfa",  "");
  locId       = prefs.getString("id",   "");
  prefs.end();
}
void saveLocationLabels() {
  prefs.begin("tempu03loc", false);
  prefs.putString("loc",  locLocation);
  prefs.putString("hub",  locHub);
  prefs.putString("area", locArea);
  prefs.putString("cfa",  locCfa);
  prefs.putString("id",   locId);
  prefs.end();
}
void initFS()     { if (!LittleFS.begin(true)) { LittleFS.format(); LittleFS.begin(); } }
void initSensor() { if (!sht4x.begin()) Serial.println("[SHT4x] Not found!"); sht4x.setPrecision(SHT4X_HIGH_PRECISION); sht4x.setHeater(SHT4X_NO_HEATER); }
void initRTD()    {
  if (max1.begin(MAX31865_3WIRE)) max1.setThresholds(0x0000,0x7FFF); else Serial.println("[t1] Init failed!");
  if (max2.begin(MAX31865_3WIRE)) max2.setThresholds(0x0000,0x7FFF); else Serial.println("[t2] Init failed!");
}
// F24+F27: Buzzer init — LEDC PWM for louder tone
// ESP32 Arduino Core v3.x API: ledcAttachChannel() replaces ledcSetup()+ledcAttachPin()
void initBuzzer() {
  ledcAttachChannel(PIN_BUZZER, BUZZER_FREQ, BUZZER_RES, BUZZER_CHANNEL);
  ledcWrite(PIN_BUZZER, 0);  // off
  Serial.println("[BUZZ] Buzzer init OK on GPIO1 (PWM 2700Hz)");
}
void initDisplay() {
  u8g2.begin();
  u8g2.setFlipMode(0);
  u8g2.setContrast(0xB8);
  u8g2.setPowerSave(1);
  displayOn = false;
}
