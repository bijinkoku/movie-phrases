(function () {
  const gridEl = document.getElementById("movie-grid");
  const langFiltersEl = document.getElementById("lang-filters");
  let manifest = null;
  let activeLang = "all";

  function buildPosterStyle(movie) {
    if (movie.coverImage) {
      return `background-image: url('${movie.coverImage}');`;
    }
    const [c1, c2] = movie.bgGradient || ["#0f172a", "#1e3a5f"];
    return `background: linear-gradient(135deg, ${c1} 0%, ${c2} 100%);`;
  }

  function renderLangFilters() {
    if (!manifest) return;
    const buttons = [
      { code: "all", label: "すべて" },
      ...manifest.languages.map((l) => ({
        code: l.code,
        label: `${l.flag} ${l.nameJa}`,
      })),
    ];

    langFiltersEl.innerHTML = buttons
      .map(
        (b) => `
        <button type="button" class="pill-btn ${activeLang === b.code ? "active" : ""}" data-lang="${b.code}">
          ${b.label}
        </button>
      `
      )
      .join("");

    langFiltersEl.querySelectorAll(".pill-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeLang = btn.dataset.lang;
        renderLangFilters();
        renderMovies();
      });
    });
  }

  function renderMovies() {
    if (!manifest) return;
    const langMap = Object.fromEntries(manifest.languages.map((l) => [l.code, l]));
    const filtered = manifest.movies.filter(
      (m) => activeLang === "all" || m.lang === activeLang
    );

    gridEl.innerHTML = filtered
      .map((movie) => {
        const lang = langMap[movie.lang] || { flag: "🎬", nameJa: movie.lang };
        const isPublished = movie.status === "published";
        const href = isPublished
          ? `movie.html?lang=${encodeURIComponent(movie.lang)}&id=${encodeURIComponent(movie.id)}`
          : "#";
        const tag = isPublished ? "a" : "div";

        return `
          <${tag} class="movie-card ${isPublished ? "" : "is-coming"}" ${
          isPublished ? `href="${href}"` : ""
        }>
            <div class="cinema-poster" style="${buildPosterStyle(movie)}">
              <div class="poster-top">
                <span class="poster-lang">${lang.flag} ${lang.nameJa}</span>
                <span class="poster-status ${isPublished ? "" : "soon"}">
                  ${isPublished ? "公開中 · 80選" : "制作準備中"}
                </span>
              </div>
              <div class="poster-center">
                <div>
                  <p class="poster-title-en">${movie.titleOriginal}</p>
                  <span class="poster-year">${movie.year} · ${movie.region}</span>
                </div>
                <span class="poster-motif" aria-hidden="true">${movie.motifIcon || "🎬"}</span>
              </div>
            </div>
            <div class="movie-card-body">
              <h3 class="movie-card-title">${movie.titleJa}</h3>
              <p class="movie-card-tagline">${movie.tagline}</p>
              <div class="movie-card-meta">
                <span>⏱️ ${movie.duration}</span>
                <span>🎯 ${movie.level}</span>
                ${movie.genre.map((g) => `<span>${g}</span>`).join("")}
              </div>
            </div>
          </${tag}>
        `;
      })
      .join("");
  }

  async function init() {
    try {
      const res = await fetch("data/movies-index.json");
      if (!res.ok) throw new Error("Failed to load manifest");
      manifest = await res.json();
      renderLangFilters();
      renderMovies();
    } catch (err) {
      gridEl.innerHTML = `<p>作品データの読み込みに失敗しました。（ローカル確認時は <code>python3 -m http.server</code> 等で開いてください）</p>`;
      console.error(err);
    }
  }

  init();
})();
