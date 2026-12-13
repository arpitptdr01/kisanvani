const DTMF_FREQS = {
  "1": [697, 1209], "2": [697, 1336], "3": [697, 1477],
  "4": [770, 1209], "5": [770, 1336], "6": [770, 1477],
  "7": [852, 1209], "8": [852, 1336], "9": [852, 1477],
  "*": [941, 1209], "0": [941, 1336], "#": [941, 1477],
};

let audioCtx = null;
let lastResponse = null;
let callActive = false;

const els = {
  backendStatusPill: document.getElementById("backendStatusPill"),
  callStateBadge: document.getElementById("callStateBadge"),
  phoneTranscript: document.getElementById("phoneTranscript"),
  callBtn: document.getElementById("callBtn"),
  micBtn: document.getElementById("micBtn"),
  hangupBtn: document.getElementById("hangupBtn"),
  queryForm: document.getElementById("queryForm"),
  languageSelect: document.getElementById("languageSelect"),
  scenarioSelect: document.getElementById("scenarioSelect"),
  villageInput: document.getElementById("villageInput"),
  mpLocationList: document.getElementById("mpLocationList"),
  queryInput: document.getElementById("queryInput"),
  analyzeBtn: document.getElementById("analyzeBtn"),
  parserBadge: document.getElementById("parserBadge"),
  analysisEmpty: document.getElementById("analysisEmpty"),
  analysisContent: document.getElementById("analysisContent"),
  detectedCrop: document.getElementById("detectedCrop"),
  detectedStage: document.getElementById("detectedStage"),
  detectedVillage: document.getElementById("detectedVillage"),
  weatherRain: document.getElementById("weatherRain"),
  weatherTemp: document.getElementById("weatherTemp"),
  weather48h: document.getElementById("weather48h"),
  confirmGate: document.getElementById("confirmGate"),
  confirmPromptText: document.getElementById("confirmPromptText"),
  editCropSelect: document.getElementById("editCropSelect"),
  editStageSelect: document.getElementById("editStageSelect"),
  editVillageInput: document.getElementById("editVillageInput"),
  confirmBtn: document.getElementById("confirmBtn"),
  advicePanel: document.getElementById("advicePanel"),
  adviceHeadline: document.getElementById("adviceHeadline"),
  adviceLocalizedText: document.getElementById("adviceLocalizedText"),
  adviceEnglishText: document.getElementById("adviceEnglishText"),
  adviceRuleLine: document.getElementById("adviceRuleLine"),
  adviceUncertaintyLine: document.getElementById("adviceUncertaintyLine"),
  speakAdviceBtn: document.getElementById("speakAdviceBtn"),
  chkDialectAccurate: document.getElementById("chkDialectAccurate"),
  chkAgronomistAgreed: document.getElementById("chkAgronomistAgreed"),
  logPilotBtn: document.getElementById("logPilotBtn"),
  pilotSaveMsg: document.getElementById("pilotSaveMsg"),
  kpiDialect: document.getElementById("kpiDialect"),
  kpiAgronomist: document.getElementById("kpiAgronomist"),
  kpiWater: document.getElementById("kpiWater"),
  kpiSeed: document.getElementById("kpiSeed"),
  pilotTableBody: document.getElementById("pilotTableBody"),
  stepCards: [
    document.getElementById("stepCard1"),
    document.getElementById("stepCard2"),
    document.getElementById("stepCard3"),
  ],
};

function highlightStep(stepIndex) {
  els.stepCards.forEach((card, idx) => {
    card.classList.toggle("active-step", idx === stepIndex);
  });
}

function playDtmf(digit) {
  const freqs = DTMF_FREQS[digit];
  if (!freqs) return;
  try {
    if (!audioCtx) {
      audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    }
    const now = audioCtx.currentTime;
    const gain = audioCtx.createGain();
    gain.gain.setValueAtTime(0.08, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.14);
    gain.connect(audioCtx.destination);

    freqs.forEach((freq) => {
      const osc = audioCtx.createOscillator();
      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, now);
      osc.connect(gain);
      osc.start(now);
      osc.stop(now + 0.14);
    });
  } catch {
    // Ignore audio context restrictions
  }
}

function speakText(text, lang) {
  if (!("speechSynthesis" in window) || !text) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = lang || els.languageSelect.value || "hi-IN";
  utterance.rate = 0.96;
  window.speechSynthesis.speak(utterance);
}

function setPhoneScreen(stateText, transcriptHtml) {
  els.callStateBadge.textContent = stateText;
  els.phoneTranscript.innerHTML = transcriptHtml;
}

async function loadHealthAndMetadata() {
  try {
    const [healthRes, metaRes] = await Promise.all([
      fetch("/api/health"),
      fetch("/api/metadata"),
    ]);
    const health = await healthRes.json();
    const meta = await metaRes.json();

    els.backendStatusPill.textContent = health.gemini_enabled
      ? "FastAPI + Gemini 4 Hydrogen + Open-Meteo"
      : "FastAPI + Multilingual Rules + Open-Meteo";

    els.editCropSelect.replaceChildren();
    meta.crops.forEach((crop) => {
      const opt = document.createElement("option");
      opt.value = crop.key;
      opt.textContent = crop.display_name;
      els.editCropSelect.appendChild(opt);
    });

    els.editStageSelect.replaceChildren();
    meta.stages.forEach((stage) => {
      const opt = document.createElement("option");
      opt.value = stage.key;
      opt.textContent = stage.label;
      els.editStageSelect.appendChild(opt);
    });

    renderLocationDatalist(meta.villages || []);
  } catch {
    els.backendStatusPill.textContent = "Backend offline";
  }
}

function renderLocationDatalist(locations) {
  if (!els.mpLocationList) return;
  els.mpLocationList.replaceChildren();
  locations.forEach((loc) => {
    const opt = document.createElement("option");
    opt.value = loc.name;
    opt.label = `${loc.name} (${loc.district} Dist., MP)`;
    els.mpLocationList.appendChild(opt);
  });
}

let locationTimer = null;
function scheduleLocationSearch(rawQuery) {
  clearTimeout(locationTimer);
  const q = rawQuery.trim();
  if (q.length < 2) return;
  locationTimer = setTimeout(async () => {
    try {
      const res = await fetch(`/api/locations?q=${encodeURIComponent(q)}&limit=30`);
      const data = await res.json();
      if (Array.isArray(data.locations) && data.locations.length > 0) {
        renderLocationDatalist(data.locations);
      }
    } catch {
      // Keep local MP catalog suggestions on offline fallback
    }
  }, 220);
}

async function loadPilotMetrics() {
  try {
    const res = await fetch("/api/pilot/metrics");
    const data = await res.json();
    els.kpiDialect.textContent = `${data.dialect_accuracy_pct}%`;
    els.kpiAgronomist.textContent = `${data.agronomist_agreement_pct}%`;
    els.kpiWater.textContent = `${data.total_water_saved_liters.toLocaleString()} L`;
    els.kpiSeed.textContent = `${data.total_seed_saved_kg} kg`;

    els.pilotTableBody.replaceChildren();
    data.recent_calls.forEach((row) => {
      const tr = document.createElement("tr");
      const savedText = row.water_saved_liters > 0
        ? `${row.water_saved_liters.toLocaleString()} L`
        : row.seed_saved_kg > 0
          ? `${row.seed_saved_kg} kg seed`
          : "—";

      tr.innerHTML = `
        <td>${row.call_id}</td>
        <td>${row.village}</td>
        <td>${row.crop}</td>
        <td><strong>${row.action_code}</strong></td>
        <td>${row.dialect_accurate ? "✓ Match" : "✕ Miss"}</td>
        <td>${row.agronomist_agreed ? "✓ Agree" : "✕ Review"}</td>
        <td>${savedText}</td>
      `;
      els.pilotTableBody.appendChild(tr);
    });
  } catch {
    // Ignore transient load errors
  }
}

function renderAnalysis(data) {
  lastResponse = data;
  els.analysisEmpty.classList.add("hidden");
  els.analysisContent.classList.remove("hidden");

  els.parserBadge.textContent = `${data.detected.parser_engine} • ${Math.round(data.detected.confidence * 100)}%`;
  els.detectedCrop.textContent = data.detected.crop_display;
  els.detectedStage.textContent = data.detected.crop_stage.replace("_", " ");
  els.detectedVillage.textContent = `${data.weather.village} (${data.weather.district}, MP)`;
  els.weatherRain.textContent = `${data.weather.rain_tomorrow_mm} mm (${data.weather.rain_prob_tomorrow_pct}%)`;
  const tempRange =
    data.weather.temp_min_c != null && data.weather.temp_max_c != null
      ? `High ${data.weather.temp_max_c}°C / Low ${data.weather.temp_min_c}°C (Now ${data.weather.temp_c}°C)`
      : `Now ${data.weather.temp_c}°C`;
  els.weatherTemp.textContent = `${tempRange} • ${data.weather.humidity_pct}% • ${data.weather.wind_kmh} km/h`;
  els.weather48h.textContent = `${data.weather.condition_label} (${data.weather.next_48h_rain_mm} mm / 48h)`;

  els.villageInput.value = data.weather.village;
  lastVillageHint = data.weather.village;
  els.editCropSelect.value = data.detected.crop;
  els.editStageSelect.value = data.detected.crop_stage;
  els.editVillageInput.value = data.weather.village;

  const lang = els.languageSelect.value;
  els.confirmPromptText.textContent = data.advice.localized_confirmation_prompt;

  if (data.requires_confirmation) {
    highlightStep(1);
    els.confirmGate.classList.remove("confirmed");
    els.advicePanel.classList.add("hidden");
    setPhoneScreen(
      "CONFIRM?",
      `<strong>IVR:</strong> ${data.advice.localized_confirmation_prompt}`
    );
    speakText(data.advice.localized_confirmation_prompt, lang);
  } else {
    highlightStep(2);
    els.confirmGate.classList.add("confirmed");
    els.advicePanel.classList.remove("hidden");
    els.adviceHeadline.textContent = data.advice.headline;
    els.adviceLocalizedText.textContent = data.advice.localized_advice;
    els.adviceEnglishText.textContent =
      data.advice.localized_advice === data.advice.spoken_advice
        ? ""
        : `English summary: ${data.advice.spoken_advice}`;
    els.adviceRuleLine.textContent = `Rule: ${data.advice.rule_citation}`;
    els.adviceUncertaintyLine.textContent = `Risk Guard: ${data.advice.uncertainty_note}`;
    els.pilotSaveMsg.textContent = "";

    setPhoneScreen(
      "ADVISED",
      `<strong>AI:</strong> ${data.advice.localized_advice}`
    );
    speakText(data.advice.localized_advice, lang);
  }
}

async function runAnalyze(confirmed = false) {
  const query = els.queryInput.value.trim();
  if (!query) return;

  callActive = true;
  highlightStep(0);
  els.analyzeBtn.disabled = true;
  setPhoneScreen("DIALING…", `<strong>Farmer:</strong> “${query}”<br/>Checking village forecast &amp; rules…`);

  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query,
        language: els.languageSelect.value,
        village_hint: els.villageInput.value.trim() || "Sehore",
        weather_scenario: els.scenarioSelect.value,
        confirmed,
      }),
    });
    const data = await res.json();
    renderAnalysis(data);
  } catch (err) {
    setPhoneScreen("ERROR", "Unable to reach KisanVaani backend.");
  } finally {
    els.analyzeBtn.disabled = false;
  }
}

async function confirmAndAdvise() {
  if (!lastResponse) return;
  try {
    const res = await fetch("/api/confirm", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: els.queryInput.value.trim(),
        language: els.languageSelect.value,
        intent: lastResponse.detected.intent,
        crop: els.editCropSelect.value,
        crop_stage: els.editStageSelect.value,
        village: els.editVillageInput.value.trim() || lastResponse.weather.village,
        weather_scenario: els.scenarioSelect.value,
      }),
    });
    const data = await res.json();
    renderAnalysis(data);
  } catch {
    setPhoneScreen("ERROR", "Confirmation failed. Please retry.");
  }
}

els.queryForm.addEventListener("submit", (e) => {
  e.preventDefault();
  runAnalyze(false);
});

els.confirmBtn.addEventListener("click", confirmAndAdvise);

els.speakAdviceBtn.addEventListener("click", () => {
  if (lastResponse) {
    speakText(lastResponse.advice.localized_advice, els.languageSelect.value);
  }
});

els.callBtn.addEventListener("click", () => {
  playDtmf("1");
  runAnalyze(false);
});

els.hangupBtn.addEventListener("click", () => {
  callActive = false;
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  highlightStep(-1);
  setPhoneScreen("IDLE", "Call ended. Dial 1800-180-1551 or press Call to start again.");
});

document.querySelectorAll(".key-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const digit = btn.dataset.digit;
    playDtmf(digit);
    if (!callActive && !lastResponse) {
      runAnalyze(false);
      return;
    }
    if (digit === "1" && lastResponse && lastResponse.requires_confirmation) {
      confirmAndAdvise();
    } else if (digit === "2" && lastResponse) {
      els.editVillageInput.focus();
      setPhoneScreen("EDIT MODE", "Update crop, stage, or village on the right, then press 1 or Confirm.");
    } else if (digit === "3" && lastResponse) {
      const text = lastResponse.requires_confirmation
        ? lastResponse.advice.localized_confirmation_prompt
        : lastResponse.advice.localized_advice;
      speakText(text, els.languageSelect.value);
    }
  });
});

document.querySelectorAll(".chip-btn").forEach((chip) => {
  chip.addEventListener("click", () => {
    if (chip.dataset.village) {
      els.villageInput.value = chip.dataset.village;
      lastVillageHint = chip.dataset.village;
    }
    els.queryInput.value = chip.dataset.query;
    els.languageSelect.value = chip.dataset.lang;
    els.scenarioSelect.value = chip.dataset.scenario;
    runAnalyze(false);
  });
});

els.logPilotBtn.addEventListener("click", async () => {
  if (!lastResponse) return;
  const payload = {
    call_id: lastResponse.call_id,
    farmer_phone_masked: `+91-98XXX-XX${Math.floor(100 + Math.random() * 899)}`,
    language: els.languageSelect.value,
    village: lastResponse.weather.village,
    crop: lastResponse.detected.crop,
    intent: lastResponse.detected.intent,
    action_code: lastResponse.advice.action_code,
    dialect_accurate: els.chkDialectAccurate.checked,
    agronomist_agreed: els.chkAgronomistAgreed.checked,
    water_saved_liters: lastResponse.advice.estimated_water_saved_liters,
    seed_saved_kg: lastResponse.advice.estimated_seed_saved_kg,
    notes: lastResponse.advice.headline,
  };

  try {
    await fetch("/api/pilot/feedback", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    els.pilotSaveMsg.textContent = `Logged ${lastResponse.call_id} to pilot DB.`;
    await loadPilotMetrics();
  } catch {
    els.pilotSaveMsg.textContent = "Failed to log call.";
  }
});

// Browser microphone voice input (Web Speech API)
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (SpeechRecognition) {
  const recognition = new SpeechRecognition();
  recognition.interimResults = false;

  els.micBtn.addEventListener("click", () => {
    recognition.lang = els.languageSelect.value || "hi-IN";
    els.micBtn.classList.add("listening");
    setPhoneScreen("LISTENING…", "Speak your crop, village, and question now…");
    recognition.start();
  });

  recognition.onresult = (event) => {
    const transcript = event.results[0][0].transcript;
    els.queryInput.value = transcript;
    els.micBtn.classList.remove("listening");
    runAnalyze(false);
  };

  recognition.onerror = () => {
    els.micBtn.classList.remove("listening");
    setPhoneScreen("MIC ERROR", "Mic permission denied or unavailable. Type your question instead.");
  };

  recognition.onend = () => {
    els.micBtn.classList.remove("listening");
  };
} else {
  els.micBtn.disabled = true;
  els.micBtn.title = "Speech recognition not supported in this browser";
}

let lastVillageHint = els.villageInput ? els.villageInput.value.trim() : "Sehore";

els.villageInput.addEventListener("input", (e) => {
  const nextVal = e.target.value;
  scheduleLocationSearch(nextVal);
  const trimmed = nextVal.trim();
  if (trimmed && lastVillageHint && els.queryInput.value.toLowerCase().includes(lastVillageHint.toLowerCase())) {
    const escaped = lastVillageHint.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    els.queryInput.value = els.queryInput.value.replace(new RegExp(`\\b${escaped}\\b`, "i"), trimmed);
    lastVillageHint = trimmed;
  }
});

els.editVillageInput.addEventListener("input", (e) => {
  scheduleLocationSearch(e.target.value);
});

loadHealthAndMetadata();
loadPilotMetrics();
