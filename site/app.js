const STORAGE_KEY = "screenshot-ai-selected";
const DEFAULT_AI = "claude";
const FALLBACK_GUIDE =
  "https://github.com/masamasamasato/screenshot-ai-shortcut/blob/main/docs/shortcuts.md";

const FALLBACK_SHORTCUTS = [
  { id: "apple", name: "Apple", icloudUrl: "", appStoreUrl: "", requiresApp: false },
  {
    id: "chatgpt",
    name: "ChatGPT",
    icloudUrl: "",
    appStoreUrl: "https://apps.apple.com/jp/app/chatgpt/id6448311069",
    requiresApp: false,
  },
  {
    id: "claude",
    name: "Claude",
    icloudUrl: "",
    appStoreUrl: "https://apps.apple.com/jp/app/claude-by-anthropic/id6473753684",
    requiresApp: true,
  },
  {
    id: "gemini",
    name: "Gemini",
    icloudUrl: "",
    appStoreUrl: "https://apps.apple.com/jp/app/google-gemini/id6477489729",
    requiresApp: true,
  },
  {
    id: "grok",
    name: "Grok",
    icloudUrl: "",
    appStoreUrl: "https://apps.apple.com/jp/app/grok/id6670324846",
    requiresApp: true,
  },
];

const buttons = [...document.querySelectorAll(".ai-btn")];
const cta = document.getElementById("cta");
const notice = document.getElementById("notice");
const storeSlot = document.getElementById("store-slot");
const storeLink = document.getElementById("store-link");

let catalog = {
  guideUrl: FALLBACK_GUIDE,
  shortcuts: FALLBACK_SHORTCUTS,
};
let selectedId = readStoredId();

function readStoredId() {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (FALLBACK_SHORTCUTS.some((item) => item.id === stored)) {
      return stored;
    }
  } catch (_error) {
    // localStorage が使えない環境でも選択操作は続ける
  }
  return DEFAULT_AI;
}

function saveSelectedId(id) {
  try {
    localStorage.setItem(STORAGE_KEY, id);
  } catch (_error) {
    // 保存できなくても画面上の選択は維持する
  }
}

function findShortcut(id) {
  return catalog.shortcuts.find((item) => item.id === id) || catalog.shortcuts[0];
}

function hasIcloudUrl(shortcut) {
  return Boolean(shortcut && String(shortcut.icloudUrl || "").trim());
}

function hideNotice() {
  notice.hidden = true;
  notice.replaceChildren();
}

function showMissingLinkNotice() {
  const guideUrl = catalog.guideUrl || FALLBACK_GUIDE;
  notice.hidden = false;
  notice.replaceChildren();
  notice.append("iCloud リンク未登録です（");
  const link = document.createElement("a");
  link.href = guideUrl;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = "作成ガイドへ";
  notice.append(link, "）");
  notice.focus();
}

function render() {
  const shortcut = findShortcut(selectedId);

  buttons.forEach((button) => {
    const isSelected = button.dataset.ai === shortcut.id;
    button.classList.toggle("is-selected", isSelected);
    button.setAttribute("aria-pressed", String(isSelected));
  });

  cta.textContent = `${shortcut.name} 用ショートカットを追加`;

  if (hasIcloudUrl(shortcut)) {
    cta.href = shortcut.icloudUrl.trim();
    cta.target = "_blank";
    cta.rel = "noopener noreferrer";
  } else {
    cta.href = catalog.guideUrl || FALLBACK_GUIDE;
    cta.target = "_blank";
    cta.rel = "noopener noreferrer";
  }

  const showStore = Boolean(shortcut.requiresApp && shortcut.appStoreUrl);
  storeSlot.classList.toggle("is-empty", !showStore);
  if (showStore) {
    storeLink.href = shortcut.appStoreUrl;
    storeLink.replaceChildren();
    storeLink.append(`${shortcut.name} アプリがまだの方は `);
    const emphasis = document.createElement("span");
    emphasis.textContent = "App Store へ ↗";
    storeLink.append(emphasis);
    storeLink.removeAttribute("aria-hidden");
    storeLink.tabIndex = 0;
  } else {
    storeLink.setAttribute("aria-hidden", "true");
    storeLink.tabIndex = -1;
  }

  hideNotice();
}

function selectAi(id) {
  selectedId = id;
  saveSelectedId(id);
  render();
}

buttons.forEach((button) => {
  button.addEventListener("click", () => {
    selectAi(button.dataset.ai);
  });
});

cta.addEventListener("click", (event) => {
  const shortcut = findShortcut(selectedId);
  if (hasIcloudUrl(shortcut)) {
    hideNotice();
    return;
  }
  event.preventDefault();
  showMissingLinkNotice();
});

async function loadCatalog() {
  try {
    const response = await fetch("shortcuts.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error("shortcuts.json を読み込めませんでした");
    }
    const data = await response.json();
    if (!Array.isArray(data.shortcuts) || data.shortcuts.length === 0) {
      throw new Error("shortcuts.json の形式が不正です");
    }
    catalog = {
      guideUrl: data.guideUrl || FALLBACK_GUIDE,
      shortcuts: data.shortcuts,
    };
    if (!catalog.shortcuts.some((item) => item.id === selectedId)) {
      selectedId = catalog.shortcuts[0].id;
    }
  } catch (_error) {
    catalog = {
      guideUrl: FALLBACK_GUIDE,
      shortcuts: FALLBACK_SHORTCUTS,
    };
  }
  render();
}

render();
loadCatalog();
