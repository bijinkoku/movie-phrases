(function () {
  const params = new URLSearchParams(window.location.search);
  const lang = params.get("lang") || "en";
  const movieId = params.get("id") || "the-shawshank-redemption";

  const favStorageKey = `movie-phrases:fav:${lang}:${movieId}`;
  let favorites = new Set(JSON.parse(localStorage.getItem(favStorageKey) || "[]"));

  let movieData = null;
  let activeChapter = "all";
  let onlyFavorites = false;
  let searchQuery = "";

  // Playback state
  let isPlaying = false;
  let playToken = 0;
  let currentIndex = 0;

  // Speech voice selection (aligned with world-daily-app)
  const speechSynthOk = typeof window !== "undefined" && "speechSynthesis" in window;
  const LANG_SPEECH_MAP = {
    en: {
      speechLang: "en-US",
      flag: "🇺🇸",
      langLabel: "英語",
      preferred: ["Samantha", "Google US English", "Ava", "Allison", "Alex", "Karen", "Daniel"],
    },
    "en-gb": {
      speechLang: "en-GB",
      flag: "🇬🇧",
      langLabel: "イギリス英語",
      preferred: ["Google UK English Female", "Serena", "Daniel", "Google UK English Male"],
    },
    ko: {
      speechLang: "ko-KR",
      flag: "🇰🇷",
      langLabel: "韓国語",
      preferred: ["Yuna", "Google 한국의", "Sora", "Minji", "SunHi"],
    },
    "zh-hk": {
      speechLang: "zh-HK",
      flag: "🇭🇰",
      langLabel: "広東語",
      preferred: ["Sinji", "Google 粵語（香港）", "HiuMaan", "WanLung"],
    },
    fr: {
      speechLang: "fr-FR",
      flag: "🇫🇷",
      langLabel: "フランス語",
      preferred: ["Thomas", "Google français", "Amélie", "Audrey", "Denise"],
    },
    hi: {
      speechLang: "hi-IN",
      flag: "🇮🇳",
      langLabel: "ヒンディー語",
      preferred: ["Lekha", "Google हिन्दी", "Swara", "Madhur"],
    },
  };
  const JA_PREFERRED_VOICES = [
    "Google 日本語",
    "Microsoft Nanami",
    "Nanami",
    "Kyoko (Enhanced)",
    "Kyoko (拡張)",
    "Kyoko (Premium)",
    "Siri",
    "O-Ren",
    "Kyoko",
    "Hattori",
  ];
  const NOVELTY_VOICE_BLOCKLIST = [
    "albert", "bad news", "bahh", "bells", "boing", "bubbles", "cellos",
    "eddy", "flo", "fred", "good news", "grandma", "grandpa", "jester",
    "junior", "kathy", "organ", "ralph", "reed", "rocko", "sandy",
    "shelley", "superstar", "trinoids", "whisper", "wobble", "zarvox",
  ];
  const voiceStorageKey = `movie-phrases:voice:${lang}`;
  let targetVoices = [];
  let selectedVoiceName = localStorage.getItem(voiceStorageKey) || "";
  let cachedJaVoice = null;

  const els = {
    cover: document.getElementById("movie-cover"),
    badges: document.getElementById("movie-badges"),
    titleJa: document.getElementById("movie-title-ja"),
    titleOriginal: document.getElementById("movie-title-original"),
    description: document.getElementById("movie-description"),
    watchLink: document.getElementById("watch-link"),
    heroPlayBtn: document.getElementById("hero-play-btn"),
    playToggleBtn: document.getElementById("play-toggle-btn"),
    prevBtn: document.getElementById("prev-btn"),
    nextBtn: document.getElementById("next-btn"),
    stopBtn: document.getElementById("stop-btn"),
    modeSelect: document.getElementById("play-mode-select"),
    rateSelect: document.getElementById("play-rate-select"),
    voiceSelect: document.getElementById("voice-select"),
    nowIndex: document.getElementById("now-playing-index"),
    nowEn: document.getElementById("now-playing-en"),
    nowJa: document.getElementById("now-playing-ja"),
    mp3Box: document.getElementById("mp3-box"),
    mp3Audio: document.getElementById("mp3-audio"),
    mp3DownloadLink: document.getElementById("mp3-download-link"),
    floatingBar: document.getElementById("floating-audio-bar"),
    floatingStatus: document.getElementById("floating-audio-status"),
    floatingText: document.getElementById("floating-audio-text"),
    floatingPrevBtn: document.getElementById("floating-prev-btn"),
    floatingNextBtn: document.getElementById("floating-next-btn"),
    floatingStopBtn: document.getElementById("floating-stop-btn"),
    chapterTabs: document.getElementById("chapter-tabs"),
    phraseSearch: document.getElementById("phrase-search"),
    favFilterBtn: document.getElementById("fav-filter-btn"),
    phraseStats: document.getElementById("phrase-stats"),
    phraseList: document.getElementById("phrase-list"),
  };

  function saveFavorites() {
    localStorage.setItem(favStorageKey, JSON.stringify([...favorites]));
  }

  function getFilteredPhrases() {
    if (!movieData) return [];
    const q = searchQuery.trim().toLowerCase();
    return movieData.phrases.filter((p) => {
      if (activeChapter !== "all" && p.chapter !== activeChapter) return false;
      if (onlyFavorites && !favorites.has(p.id)) return false;
      if (q) {
        const hay = `${p.text} ${p.ja} ${p.nuance} ${p.pronunciationTip} ${(p.alt || []).join(" ")}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  function renderHero() {
    const m = movieData.movie;
    const cfg = getLangSpeechConfig();
    document.title = `『${m.titleJa}』${cfg.langLabel || "実用"}フレーズ80選｜Movie Phrases`;

    const [c1, c2] = m.bgGradient || ["#09111f", "#1e3a5f"];
    const coverUrl = (m.homageThumbnail && m.homageThumbnail.status === "ready" && m.homageThumbnail.coverPath)
      ? m.homageThumbnail.coverPath
      : (m.coverImage || "");
    const coverStyle = coverUrl
      ? `background-image: url('${coverUrl}');`
      : `background: linear-gradient(135deg, ${c1} 0%, ${c2} 100%);`;

    els.cover.innerHTML = `
      <div class="cinema-poster" style="${coverStyle}">
        <div class="poster-top">
          <span class="poster-lang">${cfg.flag || "🎬"} ${m.region} · ${m.year}</span>
          <span class="poster-status">80フレーズ · ${m.media.duration}</span>
        </div>
        <div class="poster-center">
          <div>
            <p class="poster-title-en">${m.titleOriginal}</p>
            <span class="poster-year">${m.tagline}</span>
          </div>
          <span class="poster-motif" aria-hidden="true">${m.motifIcon || "🎬"}</span>
        </div>
      </div>
    `;

    els.badges.innerHTML = [
      `⏱️ ${m.media.duration}`,
      `🎯 ${m.level}`,
      ...m.genre,
    ]
      .map((b) => `<span>${b}</span>`)
      .join("");

    els.titleJa.textContent = `『${m.titleJa}』`;
    els.titleOriginal.textContent = `${m.titleOriginal} (${m.year})`;
    els.description.textContent = m.description;

    if (m.watchUrl) {
      els.watchLink.href = m.watchUrl;
    } else {
      els.watchLink.hidden = true;
    }

    if (m.media && m.media.mp3Url) {
      els.mp3Box.hidden = false;
      els.mp3Audio.src = m.media.mp3Url;
      if (els.mp3DownloadLink) {
        els.mp3DownloadLink.href = m.media.mp3Url;
        els.mp3DownloadLink.download = `${m.id}_full.mp3`;
      }
    }
  }

  function renderChapters() {
    const tabs = [
      { id: "all", icon: "🎬", title: "すべて (80)" },
      ...movieData.chapters.map((ch, idx) => ({
        id: ch.id,
        icon: ch.icon,
        title: `Ch.${idx + 1} ${ch.title}`,
      })),
    ];

    els.chapterTabs.innerHTML = tabs
      .map(
        (t) => `
        <button type="button" class="chapter-tab ${activeChapter === t.id ? "active" : ""}" data-ch="${t.id}">
          ${t.icon} ${t.title}
        </button>
      `
      )
      .join("");

    els.chapterTabs.querySelectorAll(".chapter-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeChapter = btn.dataset.ch;
        currentIndex = 0;
        renderChapters();
        renderPhrases();
      });
    });
  }

  function renderPhrases() {
    const list = getFilteredPhrases();
    const chMap = Object.fromEntries(movieData.chapters.map((c) => [c.id, c]));
    els.phraseStats.textContent = `表示中：${list.length} / ${movieData.phrases.length} フレーズ`;

    if (list.length === 0) {
      els.phraseList.innerHTML = `<p class="phrase-stats">条件に一致するフレーズがありません。</p>`;
      return;
    }

    els.phraseList.innerHTML = list
      .map((p, idx) => {
        const ch = chMap[p.chapter];
        const isFav = favorites.has(p.id);
        return `
          <article class="phrase-card" data-id="${p.id}" data-idx="${idx}">
            <div class="phrase-head">
              <span class="phrase-id-badge">#${String(idx + 1).padStart(2, "0")} · ${ch ? `${ch.icon} ${ch.title}` : p.chapter}</span>
              <div class="phrase-card-actions">
                <button type="button" class="icon-btn play-one-btn" data-idx="${idx}">▶ 再生</button>
                <button type="button" class="icon-btn fav-btn ${isFav ? "is-fav" : ""}" data-id="${p.id}">
                  ${isFav ? "★ 保存済" : "☆ お気に入り"}
                </button>
              </div>
            </div>
            <p class="phrase-en">${p.text}</p>
            <p class="phrase-ja">${p.ja}</p>
            <div class="phrase-pron">🗣️ ${p.pronunciationTip}</div>
            <p class="phrase-nuance">${p.nuance}</p>
            <div class="phrase-subgrid">
              <span><strong>言い換え：</strong>${(p.alt || []).join(" / ")}</span>
              <span><strong>教科書表現：</strong>${p.textbook}</span>
            </div>
          </article>
        `;
      })
      .join("");

    els.phraseList.querySelectorAll(".play-one-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.idx);
        startPlayback(idx);
      });
    });

    els.phraseList.querySelectorAll(".fav-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.dataset.id;
        if (favorites.has(id)) favorites.delete(id);
        else favorites.add(id);
        saveFavorites();
        renderPhrases();
      });
    });
  }

  function isNoveltyVoice(voice) {
    const name = (voice && voice.name ? voice.name : "").toLowerCase();
    return NOVELTY_VOICE_BLOCKLIST.some((blocked) => name.includes(blocked));
  }

  function getLangSpeechConfig() {
    return LANG_SPEECH_MAP[lang] || LANG_SPEECH_MAP.en;
  }

  function loadVoices() {
    if (!speechSynthOk) return;
    const all = window.speechSynthesis.getVoices() || [];
    if (!all.length) return;

    const cfg = getLangSpeechConfig();
    const targetLangLower = cfg.speechLang.toLowerCase();
    const baseLang = targetLangLower.split("-")[0];

    const normalizeLang = (l) => (l || "").toLowerCase().replace("_", "-");
    const exact = all.filter((v) => normalizeLang(v.lang) === targetLangLower);
    const family = all.filter((v) => normalizeLang(v.lang).startsWith(baseLang));
    const pool = exact.length ? exact : (family.length ? family : all);

    // こもった音声・ノベルティ音声を除外（除外後に空ならフォールバック）
    const cleanPool = pool.filter((v) => !isNoveltyVoice(v));
    const candidates = cleanPool.length ? cleanPool : pool;

    const sorted = [...candidates].sort((a, b) => {
      const ia = cfg.preferred.findIndex((n) => a.name.includes(n));
      const ib = cfg.preferred.findIndex((n) => b.name.includes(n));
      return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
    });
    targetVoices = sorted;

    // 日本語音声はニューラル系（Google 日本語 / Nanami / Enhanced）を最優先
    const jaPool = all.filter((v) => normalizeLang(v.lang).startsWith("ja") && !isNoveltyVoice(v));
    const jaScore = (v) => {
      const idx = JA_PREFERRED_VOICES.findIndex((n) => v.name.includes(n));
      if (idx !== -1) return idx;
      const lower = v.name.toLowerCase();
      if (lower.includes("neural") || lower.includes("natural") || lower.includes("enhanced") || lower.includes("premium")) {
        return 50;
      }
      return 99;
    };
    const jaSorted = [...jaPool].sort((a, b) => jaScore(a) - jaScore(b));
    cachedJaVoice = jaSorted[0] || null;

    if (els.voiceSelect) {
      els.voiceSelect.innerHTML = "";
      sorted.forEach((v) => {
        const opt = document.createElement("option");
        opt.value = v.name;
        opt.textContent = `${v.name.replace("Google ", "")} (${v.lang})`;
        els.voiceSelect.appendChild(opt);
      });

      const savedValid = sorted.some((v) => v.name === selectedVoiceName);
      if (savedValid) {
        els.voiceSelect.value = selectedVoiceName;
      } else if (sorted.length) {
        selectedVoiceName = sorted[0].name;
        els.voiceSelect.value = selectedVoiceName;
      }
    }
  }

  function pickVoiceForLang(langCode) {
    if (!targetVoices.length) loadVoices();
    if (langCode.toLowerCase().startsWith("ja")) {
      return cachedJaVoice;
    }
    return targetVoices.find((v) => v.name === selectedVoiceName) || targetVoices[0] || null;
  }

  function speakText(text, langCode, rate) {
    return new Promise((resolve) => {
      if (!speechSynthOk) {
        setTimeout(resolve, 600);
        return;
      }
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = langCode;
      utter.rate = rate;
      const voice = pickVoiceForLang(langCode);
      if (voice) {
        utter.voice = voice;
        utter.lang = voice.lang || langCode;
      }
      utter.onend = resolve;
      utter.onerror = resolve;
      window.speechSynthesis.speak(utter);
    });
  }

  function waitMs(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  function updatePlaybackUI(statusText = "", phraseText = "") {
    document.body.classList.toggle("is-playing-all", isPlaying);

    if (els.floatingBar) {
      els.floatingBar.hidden = !isPlaying;
      if (isPlaying) {
        if (els.floatingStatus && statusText) els.floatingStatus.textContent = statusText;
        if (els.floatingText) els.floatingText.textContent = phraseText || "";
      }
    }

    const modeLabel = els.modeSelect && els.modeSelect.value === "part1" ? "日英" : "原語のみ";
    if (els.heroPlayBtn) {
      els.heroPlayBtn.textContent = isPlaying ? "■ 聞き流しを停止" : `▶ 連続聞き流し（${modeLabel}）`;
      els.heroPlayBtn.classList.toggle("is-playing", isPlaying);
    }
    if (els.playToggleBtn) {
      els.playToggleBtn.textContent = isPlaying ? "■ 停止" : "▶ 再生";
      els.playToggleBtn.classList.toggle("is-playing", isPlaying);
    }
    if (els.stopBtn) {
      els.stopBtn.classList.toggle("btn-stop-active", isPlaying);
    }
  }

  function highlightCard(phraseId, idx, total, phrase) {
    document.querySelectorAll(".phrase-card.is-playing").forEach((el) => {
      el.classList.remove("is-playing");
    });
    const card = document.querySelector(`.phrase-card[data-id="${phraseId}"]`);
    if (card) {
      card.classList.add("is-playing");
      card.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
    els.nowIndex.textContent = `${String(idx + 1).padStart(2, "0")} / ${String(total).padStart(2, "0")}`;
    els.nowEn.textContent = phrase.text;
    els.nowJa.textContent = phrase.ja;
    updatePlaybackUI(`連続聞き流し中 (${idx + 1} / ${total})`, phrase.text);
  }

  function stopPlayback() {
    playToken += 1;
    isPlaying = false;
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    document.querySelectorAll(".phrase-card.is-playing").forEach((el) => {
      el.classList.remove("is-playing");
    });
    updatePlaybackUI();
  }

  async function startPlayback(startIdx) {
    const list = getFilteredPhrases();
    if (list.length === 0) return;

    if (els.mp3Audio && !els.mp3Audio.paused) {
      els.mp3Audio.pause();
    }
    stopPlayback();
    isPlaying = true;
    const myToken = ++playToken;
    currentIndex = Math.max(0, Math.min(startIdx, list.length - 1));
    updatePlaybackUI(`連続聞き流し中 (${currentIndex + 1} / ${list.length})`, list[currentIndex].text);

    const mode = els.modeSelect.value;
    const rate = parseFloat(els.rateSelect.value || "1.0");

    for (let i = currentIndex; i < list.length; i++) {
      if (myToken !== playToken) return;
      currentIndex = i;
      const p = list[i];
      highlightCard(p.id, i, list.length, p);

      const targetSpeechLang = getLangSpeechConfig().speechLang;
      if (mode === "part1") {
        // Part 1: 原語 → 日本語 → 原語×2
        await speakText(p.text, targetSpeechLang, rate);
        if (myToken !== playToken) return;
        await waitMs(450);
        await speakText(p.ja, "ja-JP", rate);
        if (myToken !== playToken) return;
        await waitMs(500);
        await speakText(p.text, targetSpeechLang, rate);
        if (myToken !== playToken) return;
        await waitMs(650);
        await speakText(p.text, targetSpeechLang, rate);
        if (myToken !== playToken) return;
        await waitMs(1100);
      } else {
        // 原語のみ聞き流し・シャドーイング（デフォルト）
        await speakText(p.text, targetSpeechLang, rate);
        if (myToken !== playToken) return;
        await waitMs(1100);
        await speakText(p.text, targetSpeechLang, rate);
        if (myToken !== playToken) return;
        await waitMs(1000);
      }
    }

    if (myToken === playToken) {
      stopPlayback();
    }
  }

  function bindEvents() {
    els.heroPlayBtn.addEventListener("click", () => {
      if (isPlaying) stopPlayback();
      else startPlayback(0);
    });

    if (els.modeSelect) {
      els.modeSelect.addEventListener("change", () => {
        if (!isPlaying) updatePlaybackUI();
        else startPlayback(currentIndex);
      });
    }

    if (els.voiceSelect) {
      els.voiceSelect.addEventListener("change", (e) => {
        selectedVoiceName = e.target.value;
        localStorage.setItem(voiceStorageKey, selectedVoiceName);
        if (isPlaying) {
          startPlayback(currentIndex);
        }
      });
    }

    if (els.mp3Audio) {
      els.mp3Audio.addEventListener("play", () => {
        if (isPlaying) stopPlayback();
      });
    }

    if (els.floatingStopBtn) {
      els.floatingStopBtn.addEventListener("click", () => {
        stopPlayback();
      });
    }

    if (els.floatingPrevBtn) {
      els.floatingPrevBtn.addEventListener("click", () => {
        startPlayback(Math.max(0, currentIndex - 1));
      });
    }

    if (els.floatingNextBtn) {
      els.floatingNextBtn.addEventListener("click", () => {
        const list = getFilteredPhrases();
        startPlayback(Math.min(list.length - 1, currentIndex + 1));
      });
    }

    els.playToggleBtn.addEventListener("click", () => {
      if (isPlaying) stopPlayback();
      else startPlayback(currentIndex);
    });

    els.stopBtn.addEventListener("click", () => {
      stopPlayback();
      currentIndex = 0;
    });

    els.prevBtn.addEventListener("click", () => {
      startPlayback(Math.max(0, currentIndex - 1));
    });

    els.nextBtn.addEventListener("click", () => {
      const list = getFilteredPhrases();
      startPlayback(Math.min(list.length - 1, currentIndex + 1));
    });

    els.phraseSearch.addEventListener("input", (e) => {
      searchQuery = e.target.value;
      currentIndex = 0;
      renderPhrases();
    });

    els.favFilterBtn.addEventListener("click", () => {
      onlyFavorites = !onlyFavorites;
      els.favFilterBtn.setAttribute("aria-pressed", String(onlyFavorites));
      currentIndex = 0;
      renderPhrases();
    });
  }

  async function init() {
    if (speechSynthOk) {
      loadVoices();
      window.speechSynthesis.onvoiceschanged = loadVoices;
    }
    try {
      const res = await fetch(`data/${encodeURIComponent(lang)}/${encodeURIComponent(movieId)}.json`);
      if (!res.ok) throw new Error("Movie JSON not found");
      movieData = await res.json();
      renderHero();
      renderChapters();
      renderPhrases();
      bindEvents();
    } catch (err) {
      els.titleJa.textContent = "作品データが見つかりませんでした";
      els.description.textContent = "URLのパラメータを確認するか、一覧ページへ戻ってください。";
      console.error(err);
    }
  }

  init();
})();
