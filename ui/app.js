(() => {
  "use strict";

  const I18N = {
    en: {
      drop_overlay_title: "Drop files or folders here",
      drop_overlay_sub: "Supports PNG, JPG, WebP, BMP, TIFF and entire image folders",
      brand_sub: "Local AI Raster → Vector Engine",
      btn_unload: "Unload",
      btn_unload_title: "Unload from VRAM",
      gpu_pill_title: "Real-time GPU and VRAM usage",
      theme_title: "UI Theme",
      btn_open_outputs: "📁 SVG Folder",
      btn_open_outputs_title: "Open SVG output folder",
      btn_settings: "⚙ Settings",
      btn_settings_title: "Generation settings",
      dropzone_title: "Drag & Drop images or folder",
      dropzone_sub: "Drag & Drop • Batch queue",
      btn_pick_files: "+ Images",
      btn_pick_folder: "+ Folder (pack)",
      btn_start: "▶ Start",
      btn_start_title: "Start / Resume queue",
      btn_pause: "⏸ Pause",
      btn_pause_title: "Pause",
      btn_stop: "⏹ Stop",
      btn_stop_title: "Stop current generation",
      btn_clear_title: "Clear completed",
      queue_empty: "Queue is empty.<br/>Drop images or select a folder.",
      tab_split: "Split",
      tab_compare: "Slider",
      tab_svg: "SVG Only",
      tab_code: "SVG Code",
      btn_checker_title: "Transparency checkerboard",
      btn_zoom_out_title: "Zoom out",
      btn_zoom_in_title: "Zoom in",
      btn_zoom_fit: "Reset",
      btn_zoom_fit_title: "Reset zoom",
      btn_copy_svg: "📋 Copy SVG",
      btn_copied: "✓ Copied",
      btn_save_svg: "💾 Download",
      empty_title: "Ready to vectorize",
      empty_desc: "Drop a PNG, JPG, logo, diagram, UI screenshot, or an entire folder.<br/><strong>baidu/Unlimited-SVG</strong> runs 100% locally on your GPU.",
      pane_original: "Original (Raster)",
      pane_svg: "SVG Result",
      log_title: "Event Console",
      log_ready: "Ready",
      settings_title: "Unlimited-SVG Settings",
      set_backend_label: "Inference Backend",
      backend_tf: "Local GPU (Transformers)",
      backend_vllm: "vLLM Server (WSL2 / Linux — Fast)",
      set_vllm_model: "vLLM Model Name",
      set_vllm_url: "vLLM Endpoint URL",
      btn_start_vllm: "Launch WSL2",
      btn_stop_vllm: "Stop",
      btn_test_vllm: "Test",
      vllm_active: "vLLM External",
      set_temp_label: "Temperature",
      preset_exact: "0.0 (CAD / Logo / Exact)",
      preset_balanced: "0.2 (Balanced)",
      preset_photo: "0.6 (Photo / Art)",
      set_res_label: "Input Resolution",
      res_2048: "2048 × 2048 (Max detail)",
      res_1024: "1024 × 1024 (Faster)",
      set_device_label: "Device",
      dev_auto: "Auto (CUDA GPU)",
      dev_cuda: "CUDA GPU Only",
      dev_cpu: "CPU Only (slow)",
      set_max_tokens: "Max Tokens",
      set_output_dir: "SVG Output Folder",
      btn_browse: "Browse...",
      chk_alongside: "Save .svg alongside source image",
      chk_save_txt: "Also save raw output (.txt)",
      chk_auto_start: "Auto-start queue when files are added",
      btn_save_settings: "Save Settings",
      model_ready: "Ready",
      model_downloading: "Downloading model...",
      model_loading: "Loading into GPU...",
      model_error: "Model error",
      model_retry: "Retry",
      model_unloaded_local: "Unloaded (local)",
      model_not_downloaded: "Not downloaded",
      model_load_gpu: "Load GPU",
      model_dl_load: "Download & Load",
      queue_counts: "Queue: {total} ({done} done)",
      no_active_file: "No active file",
      waiting_gen: "Waiting for generation...",
      st_queued: "Queued",
      st_running: "Running",
      st_done: "Done",
      st_error: "Error",
      st_cancelled: "Cancelled",
      act_up: "Move up",
      act_down: "Move down",
      act_retry: "Retry",
      act_del: "Remove",
    },
    ru: {
      drop_overlay_title: "Отпустите файлы или папки сюда",
      drop_overlay_sub: "Поддерживаются PNG, JPG, WebP, BMP, TIFF и целые папки с картинками",
      brand_sub: "Local AI Raster → Vector Engine",
      btn_unload: "Выгрузить",
      btn_unload_title: "Выгрузить из VRAM",
      gpu_pill_title: "Использование видеокарты и памяти в реальном времени",
      theme_title: "Выбор темы интерфейса",
      btn_open_outputs: "📁 Папка SVG",
      btn_open_outputs_title: "Открыть папку с готовыми SVG",
      btn_settings: "⚙ Настройки",
      btn_settings_title: "Настройки генерации",
      dropzone_title: "Перетащите картинки или папку",
      dropzone_sub: "Drag & Drop • Пакетная загрузка",
      btn_pick_files: "+ Картинки",
      btn_pick_folder: "+ Папка (пак)",
      btn_start: "▶ Старт",
      btn_start_title: "Запустить / Продолжить очередь",
      btn_pause: "⏸ Пауза",
      btn_pause_title: "Пауза",
      btn_stop: "⏹ Стоп",
      btn_stop_title: "Остановить текущую генерацию",
      btn_clear_title: "Очистить завершённые",
      queue_empty: "Очередь пуста.<br/>Перетащите изображения или выберите папку.",
      tab_split: "Сплит",
      tab_compare: "Слайдер",
      tab_svg: "Только SVG",
      tab_code: "SVG Код",
      btn_checker_title: "Шахматный фон прозрачности",
      btn_zoom_out_title: "Уменьшить",
      btn_zoom_in_title: "Увеличить",
      btn_zoom_fit: "Сброс",
      btn_zoom_fit_title: "Сбросить масштаб",
      btn_copy_svg: "📋 Копировать SVG",
      btn_copied: "✓ Скопировано",
      btn_save_svg: "💾 Скачать",
      empty_title: "Готово к векторизации",
      empty_desc: "Перетащите PNG, JPG, логотип, схему, UI-скриншот или целую папку.<br/>Модель <strong>baidu/Unlimited-SVG</strong> работает 100% локально на вашей видеокарте.",
      pane_original: "Оригинал (Растр)",
      pane_svg: "SVG Результат",
      log_title: "Консоль событий",
      log_ready: "Готов к работе",
      settings_title: "Настройки Unlimited-SVG",
      set_backend_label: "Бэкенд инференса",
      backend_tf: "Локальный GPU (Transformers)",
      backend_vllm: "Сервер vLLM (WSL2 / Linux — Быстрый)",
      set_vllm_model: "Имя модели в vLLM",
      set_vllm_url: "URL сервера vLLM",
      btn_start_vllm: "Запустить WSL2",
      btn_stop_vllm: "Стоп",
      btn_test_vllm: "Проверить",
      vllm_active: "vLLM Внешний",
      set_temp_label: "Температура (Temperature)",
      preset_exact: "0.0 (CAD / Лого / Точно)",
      preset_balanced: "0.2 (Баланс)",
      preset_photo: "0.6 (Фото / Арт)",
      set_res_label: "Разрешение входа",
      res_2048: "2048 × 2048 (Макс. детализация)",
      res_1024: "1024 × 1024 (Быстрее)",
      set_device_label: "Устройство (Device)",
      dev_auto: "Auto (CUDA GPU)",
      dev_cuda: "Только CUDA GPU",
      dev_cpu: "Только CPU (медленно)",
      set_max_tokens: "Максимум токенов",
      set_output_dir: "Папка сохранения SVG",
      btn_browse: "Выбрать...",
      chk_alongside: "Сохранять .svg рядом с исходным файлом",
      chk_save_txt: "Сохранять также сырой вывод (.txt)",
      chk_auto_start: "Автоматически запускать очередь при добавлении файлов",
      btn_save_settings: "Сохранить настройки",
      model_ready: "Готова",
      model_downloading: "Скачивание модели...",
      model_loading: "Загрузка в GPU...",
      model_error: "Ошибка модели",
      model_retry: "Повторить",
      model_unloaded_local: "Не загружена (локально)",
      model_not_downloaded: "Не скачана",
      model_load_gpu: "Загрузить GPU",
      model_dl_load: "Скачать и загрузить",
      queue_counts: "Очередь: {total} (готово {done})",
      no_active_file: "Нет активного файла",
      waiting_gen: "Ожидание генерации...",
      st_queued: "В очереди",
      st_running: "Генерация",
      st_done: "Готово",
      st_error: "Ошибка",
      st_cancelled: "Отменено",
      act_up: "Вверх",
      act_down: "Вниз",
      act_retry: "Повторить",
      act_del: "Удалить",
    },
  };

  const state = {
    lang: "en",
    selectedId: null,
    activeId: null,
    viewMode: "split",
    zoom: 1,
    panX: 0,
    panY: 0,
    svgCache: new Map(),
    liveSvg: null,
    liveCode: "",
    modelStatus: null,
    queue: { paused: false, active_item_id: null, items: [], counts: {} },
    settings: {},
    ws: null,
  };

  const $ = (id) => document.getElementById(id);

  function t(key) {
    return (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;
  }

  function applyLanguage(lang) {
    state.lang = I18N[lang] ? lang : "en";
    document.documentElement.setAttribute("lang", state.lang);
    $("lang-select").value = state.lang;

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      const val = t(key);
      if (val.includes("<")) el.innerHTML = val;
      else el.textContent = val;
    });
    document.querySelectorAll("[data-i18n-title]").forEach((el) => {
      el.setAttribute("title", t(el.getAttribute("data-i18n-title")));
    });

    if (!$("log-body").children.length) {
      $("log-last-msg").textContent = t("log_ready");
    }
    if (state.modelStatus) renderModelStatus(state.modelStatus);
    renderQueue(state.queue);
  }

  // --- API Helpers ---
  async function api(path, opts = {}) {
    const res = await fetch(path, opts);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }

  async function postJson(path, body = {}) {
    return api(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  }

  // --- Theme & Language ---
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme || "obsidian");
    $("theme-select").value = theme || "obsidian";
  }

  $("theme-select").addEventListener("change", async (e) => {
    const theme = e.target.value;
    applyTheme(theme);
    await postJson("/api/settings", { theme });
  });

  $("lang-select").addEventListener("change", async (e) => {
    const language = e.target.value;
    applyLanguage(language);
    await postJson("/api/settings", { language });
  });

  // --- Model & GPU Telemetry ---
  function renderModelStatus(m) {
    state.modelStatus = m;
    const dot = $("model-dot");
    const txt = $("model-status-text");
    const btnLoad = $("btn-load-model");
    const btnUnload = $("btn-unload-model");

    dot.className = "dot";
    if ((state.settings?.backend || "transformers") === "vllm") {
      dot.classList.add("ready");
      txt.textContent = `${t("vllm_active")} (${state.settings.vllm_model || "Unlimited-SVG"})`;
      btnLoad.classList.add("hidden");
      btnUnload.classList.toggle("hidden", m.status !== "ready");
      return;
    }
    if (m.status === "ready") {
      dot.classList.add("ready");
      txt.textContent = `${t("model_ready")} (${m.device.toUpperCase()} ${m.dtype})`;
      btnLoad.classList.add("hidden");
      btnUnload.classList.remove("hidden");
    } else if (m.status === "loading" || m.status === "downloading") {
      dot.classList.add("loading");
      txt.textContent = m.status === "downloading" ? t("model_downloading") : t("model_loading");
      btnLoad.classList.add("hidden");
      btnUnload.classList.add("hidden");
    } else if (m.status === "error") {
      dot.classList.add("error");
      txt.textContent = t("model_error");
      btnLoad.textContent = t("model_retry");
      btnLoad.classList.remove("hidden");
      btnUnload.classList.add("hidden");
    } else {
      txt.textContent = m.downloaded ? t("model_unloaded_local") : t("model_not_downloaded");
      btnLoad.textContent = m.downloaded ? t("model_load_gpu") : t("model_dl_load");
      btnLoad.classList.remove("hidden");
      btnUnload.classList.add("hidden");
    }
  }

  function renderTelemetry(tData) {
    if (!tData) return;
    $("gpu-name").textContent = tData.gpu_name || "CPU";
    if (tData.vram_total_mb > 0) {
      const usedGb = (tData.vram_used_mb / 1024).toFixed(1);
      const totalGb = (tData.vram_total_mb / 1024).toFixed(1);
      const pct = Math.min(100, Math.round((tData.vram_used_mb / tData.vram_total_mb) * 100));
      $("vram-bar").style.width = `${pct}%`;
      const temp = tData.temp_c !== null && tData.temp_c !== undefined ? ` • ${tData.temp_c}°C` : "";
      $("gpu-metrics").textContent = `VRAM ${usedGb}/${totalGb} GB • GPU ${tData.gpu_util}%${temp}`;
    } else {
      $("vram-bar").style.width = "0%";
      $("gpu-metrics").textContent = `CPU ${tData.cpu_percent}% • RAM ${tData.ram_used_gb}/${tData.ram_total_gb} GB`;
    }
  }

  $("btn-load-model").addEventListener("click", () => postJson("/api/model/load"));
  $("btn-unload-model").addEventListener("click", () => postJson("/api/model/unload"));

  // --- Logs ---
  function appendLog(entry) {
    const body = $("log-body");
    const line = document.createElement("div");
    line.className = `log-line ${entry.level || "info"}`;
    line.textContent = `[${entry.ts}] ${entry.message}`;
    body.appendChild(line);
    if (body.children.length > 200) body.removeChild(body.firstChild);
    body.scrollTop = body.scrollHeight;
    $("log-last-msg").textContent = entry.message;
  }

  $("log-toggle").addEventListener("click", () => {
    $("log-drawer").classList.toggle("open");
  });

  // --- Queue Rendering & Controls ---
  function renderQueue(q) {
    state.queue = q;
    state.activeId = q.active_item_id;

    const c = q.counts || {};
    $("queue-counts").textContent = t("queue_counts")
      .replace("{total}", c.total || 0)
      .replace("{done}", c.done || 0);

    const hasRunning = (c.running || 0) > 0;
    $("btn-queue-cancel").classList.toggle("hidden", !hasRunning);
    $("btn-queue-pause").classList.toggle("hidden", q.paused || !hasRunning);
    $("btn-queue-start").classList.toggle("hidden", !q.paused && hasRunning);

    const list = $("queue-list");
    if (!q.items || q.items.length === 0) {
      list.innerHTML = `<div class="queue-empty">${t("queue_empty")}</div>`;
      refreshStage();
      return;
    }

    if (!state.selectedId || !q.items.some((i) => i.id === state.selectedId)) {
      state.selectedId = q.active_item_id || q.items[0].id;
    }

    list.innerHTML = "";
    for (const item of q.items) {
      const el = document.createElement("div");
      el.className = `q-item ${item.id === state.selectedId ? "selected" : ""} ${item.status}`;
      el.dataset.id = item.id;

      const metaParts = [`<span class="q-badge ${item.status}">${statusLabel(item.status)}</span>`];
      if (item.status === "done" && item.elapsed_s) {
        metaParts.push(`${item.elapsed_s}s`);
        if (item.stats?.paths !== undefined) metaParts.push(`${item.stats.paths} paths`);
      } else if (item.status === "error" && item.error) {
        metaParts.push(`<span title="${escapeHtml(item.error)}">${t("st_error")}</span>`);
      }

      el.innerHTML = `
        <img class="q-thumb" src="/api/item/${item.id}/input" loading="lazy" alt="" />
        <div class="q-info">
          <div class="q-name" title="${escapeHtml(item.filename)}">${escapeHtml(item.filename)}</div>
          <div class="q-meta">${metaParts.join(" · ")}</div>
        </div>
        <div class="q-actions">
          ${item.status !== "running" ? `<button class="btn btn-xs btn-ghost act-up" title="${t("act_up")}">↑</button>` : ""}
          ${item.status !== "running" ? `<button class="btn btn-xs btn-ghost act-down" title="${t("act_down")}">↓</button>` : ""}
          ${item.status === "error" || item.status === "cancelled" || item.status === "done" ? `<button class="btn btn-xs btn-ghost act-retry" title="${t("act_retry")}">↻</button>` : ""}
          <button class="btn btn-xs btn-ghost act-del" title="${t("act_del")}">✕</button>
        </div>
      `;

      el.addEventListener("click", (ev) => {
        if (ev.target.closest("button")) return;
        selectItem(item.id);
      });
      el.querySelector(".act-up")?.addEventListener("click", () => postJson(`/api/queue/${item.id}/move`, { direction: -1 }));
      el.querySelector(".act-down")?.addEventListener("click", () => postJson(`/api/queue/${item.id}/move`, { direction: 1 }));
      el.querySelector(".act-retry")?.addEventListener("click", () => postJson(`/api/queue/${item.id}/retry`));
      el.querySelector(".act-del")?.addEventListener("click", () => fetch(`/api/queue/${item.id}`, { method: "DELETE" }));

      list.appendChild(el);
    }

    refreshStage();
  }

  function statusLabel(st) {
    const map = {
      queued: t("st_queued"),
      running: t("st_running"),
      done: t("st_done"),
      error: t("st_error"),
      cancelled: t("st_cancelled"),
    };
    return map[st] || st;
  }

  async function selectItem(id) {
    state.selectedId = id;
    document.querySelectorAll(".q-item").forEach((n) => n.classList.toggle("selected", n.dataset.id === id));
    await refreshStage();
  }

  async function refreshStage() {
    const item = state.queue.items.find((i) => i.id === state.selectedId);
    const hasItem = Boolean(item);

    $("stage-empty").classList.toggle("hidden", hasItem);
    $("view-split").classList.toggle("hidden", !hasItem || state.viewMode !== "split");
    $("view-compare").classList.toggle("hidden", !hasItem || state.viewMode !== "compare");
    $("view-svg").classList.toggle("hidden", !hasItem || state.viewMode !== "svg");
    $("view-code").classList.toggle("hidden", !hasItem || state.viewMode !== "code");

    if (!item) {
      $("active-item-badge").textContent = t("no_active_file");
      $("btn-copy-svg").disabled = true;
      $("btn-save-svg").disabled = true;
      return;
    }

    $("active-item-badge").textContent = item.filename;
    const imgUrl = `/api/item/${item.id}/input`;
    if ($("img-original").getAttribute("src") !== imgUrl) {
      $("img-original").src = imgUrl;
      $("compare-img-orig").src = imgUrl;
    }

    const isLive = item.status === "running" && item.id === state.activeId;
    $("live-badge").classList.toggle("hidden", !isLive);

    let svgText = null;
    if (isLive && state.liveSvg) {
      svgText = state.liveSvg;
    } else if (item.status === "done") {
      if (state.svgCache.has(item.id)) {
        svgText = state.svgCache.get(item.id);
      } else {
        try {
          const res = await fetch(`/api/item/${item.id}/svg`);
          if (res.ok) {
            svgText = await res.text();
            state.svgCache.set(item.id, svgText);
          }
        } catch (_) {}
      }
    }

    renderSvgIntoContainers(svgText, isLive ? state.liveCode : svgText);

    if (item.status === "done" && item.stats) {
      $("stat-elements").textContent =
        `${item.stats.paths || 0} paths · ${item.stats.shapes || 0} shapes · ${Math.round((item.stats.bytes || 0) / 1024)} KB`;
      $("stat-speed").textContent = item.elapsed_s ? `${item.elapsed_s}s` : "";
    } else if (!isLive) {
      $("stat-elements").textContent = "";
      $("stat-speed").textContent = "";
    }

    const canExport = Boolean(svgText);
    $("btn-copy-svg").disabled = !canExport;
    $("btn-save-svg").disabled = !canExport;
  }

  function renderSvgIntoContainers(svgText, codeText) {
    const placeholder = `<div style="color:var(--text-muted);font-size:12px;">${t("waiting_gen")}</div>`;
    const html = svgText || placeholder;
    $("svg-preview-split").innerHTML = html;
    $("compare-svg-wrap").innerHTML = svgText || "";
    $("svg-preview-only").innerHTML = html;

    document.querySelectorAll("#svg-preview-split svg, #compare-svg-wrap svg, #svg-preview-only svg").forEach((svg) => {
      svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
      svg.style.width = "100%";
      svg.style.height = "100%";
    });

    const codeEl = $("svg-code-pre").querySelector("code");
    codeEl.textContent = codeText || "";
    applyZoomTransform();
  }

  // --- View Tabs ---
  document.querySelectorAll(".view-tabs .tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".view-tabs .tab").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.viewMode = btn.dataset.view;
      refreshStage();
    });
  });

  // --- Zoom & Pan ---
  function applyZoomTransform() {
    const tStr = `translate(${state.panX}px, ${state.panY}px) scale(${state.zoom})`;
    document.querySelectorAll(".zoomable > img, .zoomable > svg, #compare-container").forEach((el) => {
      el.style.transform = tStr;
    });
    $("zoom-label").textContent = `${Math.round(state.zoom * 100)}%`;
  }

  $("btn-zoom-in").addEventListener("click", () => {
    state.zoom = Math.min(8, state.zoom * 1.25);
    applyZoomTransform();
  });
  $("btn-zoom-out").addEventListener("click", () => {
    state.zoom = Math.max(0.2, state.zoom / 1.25);
    applyZoomTransform();
  });
  $("btn-zoom-fit").addEventListener("click", () => {
    state.zoom = 1;
    state.panX = 0;
    state.panY = 0;
    applyZoomTransform();
  });

  $("stage-canvas").addEventListener("wheel", (e) => {
    if (state.viewMode === "code") return;
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.12 : 0.89;
    state.zoom = Math.min(10, Math.max(0.2, state.zoom * factor));
    applyZoomTransform();
  }, { passive: false });

  $("btn-checker").addEventListener("click", () => {
    $("btn-checker").classList.toggle("active");
    $("stage-canvas").classList.toggle("checker-bg");
  });

  // --- Compare Slider ---
  let draggingSlider = false;
  $("compare-divider").addEventListener("mousedown", () => (draggingSlider = true));
  window.addEventListener("mouseup", () => (draggingSlider = false));
  window.addEventListener("mousemove", (e) => {
    if (!draggingSlider) return;
    const rect = $("compare-container").getBoundingClientRect();
    const pct = Math.max(0, Math.min(100, ((e.clientX - rect.left) / rect.width) * 100));
    $("compare-divider").style.left = `${pct}%`;
    $("compare-svg-wrap").style.clipPath = `inset(0 0 0 ${pct}%)`;
  });

  // --- Copy / Save SVG ---
  function getCurrentSvg() {
    if (state.selectedId && state.svgCache.has(state.selectedId)) {
      return state.svgCache.get(state.selectedId);
    }
    return state.liveSvg;
  }

  $("btn-copy-svg").addEventListener("click", async () => {
    const svg = getCurrentSvg();
    if (!svg) return;
    await navigator.clipboard.writeText(svg);
    $("btn-copy-svg").textContent = t("btn_copied");
    setTimeout(() => ($("btn-copy-svg").textContent = t("btn_copy_svg")), 1500);
  });

  $("btn-save-svg").addEventListener("click", () => {
    const svg = getCurrentSvg();
    if (!svg) return;
    const item = state.queue.items.find((i) => i.id === state.selectedId);
    const name = (item?.filename || "vector").replace(/\.[^.]+$/, "") + ".svg";
    const blob = new Blob([svg], { type: "image/svg+xml;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    URL.revokeObjectURL(a.href);
  });

  // --- Queue Buttons ---
  $("btn-queue-start").addEventListener("click", () => postJson("/api/queue/start"));
  $("btn-queue-pause").addEventListener("click", () => postJson("/api/queue/pause"));
  $("btn-queue-cancel").addEventListener("click", () => postJson("/api/queue/cancel"));
  $("btn-queue-clear").addEventListener("click", () => postJson("/api/queue/clear-completed"));
  $("btn-open-outputs").addEventListener("click", () => postJson("/api/open-output-folder"));

  // --- File & Folder Pickers ---
  $("btn-pick-files").addEventListener("click", async () => {
    const res = await postJson("/api/dialog/pick-files");
    if (res.unsupported) $("file-input-hidden").click();
  });
  $("btn-pick-folder").addEventListener("click", async () => {
    const res = await postJson("/api/dialog/pick-folder");
    if (res.unsupported) $("folder-input-hidden").click();
  });

  async function uploadFileList(fileList) {
    const fd = new FormData();
    let count = 0;
    for (const f of fileList) {
      if (f.type.startsWith("image/") || /\.(png|jpe?g|webp|bmp|tiff?|gif)$/i.test(f.name)) {
        fd.append("files", f, f.name);
        count++;
      }
    }
    if (count === 0) return;
    await fetch("/api/queue/upload", { method: "POST", body: fd });
  }

  $("file-input-hidden").addEventListener("change", (e) => {
    uploadFileList(e.target.files);
    e.target.value = "";
  });
  $("folder-input-hidden").addEventListener("change", (e) => {
    uploadFileList(e.target.files);
    e.target.value = "";
  });

  // --- Drag & Drop Visuals + Browser Fallback ---
  let dragDepth = 0;
  window.addEventListener("dragenter", (e) => {
    e.preventDefault();
    dragDepth++;
    $("drop-overlay").classList.remove("hidden");
    $("dropzone").classList.add("drag-over");
  });
  window.addEventListener("dragover", (e) => e.preventDefault());
  window.addEventListener("dragleave", (e) => {
    e.preventDefault();
    dragDepth = Math.max(0, dragDepth - 1);
    if (dragDepth === 0) {
      $("drop-overlay").classList.add("hidden");
      $("dropzone").classList.remove("drag-over");
    }
  });
  window.addEventListener("drop", async (e) => {
    e.preventDefault();
    dragDepth = 0;
    $("drop-overlay").classList.add("hidden");
    $("dropzone").classList.remove("drag-over");

    if (!window.pywebview && e.dataTransfer?.files?.length) {
      await uploadFileList(e.dataTransfer.files);
    }
  });

  // --- Settings Modal ---
  function toggleVllmFields() {
    const isVllm = $("set-backend").value === "vllm";
    $("vllm-url-row").classList.toggle("hidden", !isVllm);
    $("set-vllm-model").parentElement.classList.toggle("hidden", !isVllm);
  }

  function openSettings() {
    const s = state.settings;
    $("set-backend").value = s.backend ?? "transformers";
    $("set-vllm-url").value = s.vllm_url ?? "http://127.0.0.1:10000/v1";
    $("set-vllm-model").value = s.vllm_model ?? "Unlimited-SVG";
    $("vllm-test-status").textContent = "";
    toggleVllmFields();
    $("set-temp").value = s.temperature ?? 0;
    $("lbl-temp").textContent = Number(s.temperature ?? 0).toFixed(2);
    $("set-base-size").value = String(s.base_size ?? 2048);
    $("set-device").value = s.device ?? "auto";
    $("set-max-tokens").value = s.max_new_tokens ?? 30000;
    $("set-rep-penalty").value = s.repetition_penalty ?? 1.0;
    $("set-output-dir").value = s.output_dir ?? "";
    $("set-alongside").checked = Boolean(s.save_alongside_source);
    $("set-save-txt").checked = Boolean(s.save_raw_txt);
    $("set-auto-start").checked = s.auto_start_queue === true;
    $("settings-modal").classList.remove("hidden");
  }

  $("set-backend").addEventListener("change", toggleVllmFields);
  $("btn-start-vllm").addEventListener("click", async () => {
    $("vllm-test-status").textContent = "Starting WSL2 vLLM (check Event Console)...";
    try {
      const m = $("set-vllm-url").value.match(/:(\d+)/);
      const port = m ? parseInt(m[1], 10) : 10000;
      await postJson(`/api/vllm/start?port=${port}`);
    } catch (err) {
      $("vllm-test-status").textContent = `Error: ${err.message}`;
    }
  });
  $("btn-stop-vllm").addEventListener("click", async () => {
    await postJson("/api/vllm/stop");
    $("vllm-test-status").textContent = "Stopped";
  });
  $("btn-test-vllm").addEventListener("click", async () => {
    const url = $("set-vllm-url").value.trim();
    $("vllm-test-status").textContent = "...";
    try {
      const res = await api(`/api/vllm/check?url=${encodeURIComponent(url)}`);
      $("vllm-test-status").textContent = res.ok
        ? `OK (${(res.models || []).join(", ") || "connected"})`
        : `Error: ${res.error}`;
    } catch (err) {
      $("vllm-test-status").textContent = `Error: ${err.message}`;
    }
  });
  $("btn-settings").addEventListener("click", openSettings);
  $("btn-close-settings").addEventListener("click", () => $("settings-modal").classList.add("hidden"));
  $("set-temp").addEventListener("input", (e) => {
    $("lbl-temp").textContent = Number(e.target.value).toFixed(2);
  });
  document.querySelectorAll(".preset-temp").forEach((btn) => {
    btn.addEventListener("click", () => {
      $("set-temp").value = btn.dataset.val;
      $("lbl-temp").textContent = Number(btn.dataset.val).toFixed(2);
    });
  });
  $("btn-pick-output").addEventListener("click", async () => {
    const res = await postJson("/api/dialog/pick-output-folder");
    if (res.path) $("set-output-dir").value = res.path;
  });
  $("btn-save-settings").addEventListener("click", async () => {
    const updated = await postJson("/api/settings", {
      backend: $("set-backend").value,
      vllm_url: $("set-vllm-url").value.trim(),
      vllm_model: $("set-vllm-model").value.trim() || "Unlimited-SVG",
      temperature: parseFloat($("set-temp").value),
      base_size: parseInt($("set-base-size").value, 10),
      device: $("set-device").value,
      max_new_tokens: parseInt($("set-max-tokens").value, 10),
      repetition_penalty: parseFloat($("set-rep-penalty").value),
      save_alongside_source: $("set-alongside").checked,
      save_raw_txt: $("set-save-txt").checked,
      auto_start_queue: $("set-auto-start").checked,
    });
    state.settings = updated;
    $("settings-modal").classList.add("hidden");
  });

  // --- WebSocket Real-Time Updates ---
  function connectWs() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${proto}//${location.host}/ws`);
    state.ws = ws;

    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      const { type, data } = msg;

      if (type === "telemetry") {
        renderTelemetry(data);
      } else if (type === "model_status") {
        renderModelStatus(data);
      } else if (type === "queue_update") {
        renderQueue(data);
      } else if (type === "settings_update") {
        state.settings = data;
        applyTheme(data.theme);
        if (data.language) applyLanguage(data.language);
        if (state.modelStatus) renderModelStatus(state.modelStatus);
      } else if (type === "log") {
        appendLog(data);
      } else if (type === "stream_chunk") {
        state.activeId = data.item_id;
        state.liveSvg = data.preview_svg || state.liveSvg;
        state.liveCode = data.partial_tail || "";
        if (state.selectedId === data.item_id) {
          $("live-badge").classList.remove("hidden");
          $("stat-speed").textContent = `${data.elapsed_s}s · ${data.chunks} chunks · ${data.cps} ch/s`;
          if (data.preview_svg) {
            renderSvgIntoContainers(data.preview_svg, data.partial_tail);
          } else {
            $("svg-code-pre").querySelector("code").textContent = data.partial_tail;
          }
        }
      } else if (type === "item_done") {
        if (data.item && data.svg) {
          state.svgCache.set(data.item.id, data.svg);
          state.liveSvg = null;
          state.liveCode = "";
          if (state.selectedId === data.item.id) {
            refreshStage();
          }
        }
      }
    };

    ws.onclose = () => setTimeout(connectWs, 1500);
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  // --- Boot ---
  async function init() {
    const initial = await api("/api/status");
    state.settings = initial.settings || {};
    applyTheme(state.settings.theme);
    applyLanguage(state.settings.language || "en");
    renderModelStatus(initial.model);
    renderTelemetry(initial.telemetry);
    renderQueue(initial.queue);
    (initial.logs || []).forEach(appendLog);
    connectWs();
  }

  init();
})();
