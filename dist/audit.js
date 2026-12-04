"use strict";

const element = (id) => document.getElementById(id);
const format = new Intl.NumberFormat("en-US");
const maxShown = 50;
const filters = element("symbol-query");
const list = element("symbol-list");
let selected;
let mintStatuses = {};

function textNode(tag, value, className) {
  const node = document.createElement(tag);
  node.textContent = value;
  if (className) node.className = className;
  return node;
}

function link(label, url) {
  const anchor = textNode("a", label);
  anchor.href = url;
  return anchor;
}

function mintCard(mint) {
  const card = document.createElement("div");
  card.className = "mint";
  const names = Array.from(new Set(mint.listings.map((coin) => coin.name)));
  card.append(textNode("strong", names.join(" / ")), textNode("code", mint.address));
  if (mintStatuses[mint.address]) {
    card.append(textNode("span", mintStatuses[mint.address], "quiet"));
  }

  const links = document.createElement("div");
  links.className = "mint-links";
  for (const coin of mint.listings) {
    links.append(link(coin.id, "https://www.coingecko.com/en/coins/" + encodeURIComponent(coin.id)));
  }
  links.append(link("Solscan", "https://solscan.io/token/" + encodeURIComponent(mint.address)));
  card.append(links);
  return card;
}

function showGroup(group) {
  selected = group?.symbol;
  for (const button of list.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", String(button.dataset.symbol === selected));
  }
  const mints = element("mint-list");
  if (!group) {
    element("selected-title").textContent = "Mint addresses";
    element("selected-summary").textContent = "No shared symbols match this search.";
    element("exact-pairs").textContent = "–";
    element("wrong-pairs").textContent = "–";
    mints.replaceChildren();
    return;
  }

  const count = group.mints.length;
  element("selected-title").textContent = group.symbol.toUpperCase();
  element("selected-summary").textContent =
    count + " distinct Solana mints share this symbol in the CoinGecko snapshot.";
  element("exact-pairs").textContent = format.format(count);
  element("wrong-pairs").textContent = format.format(group.cross_mint_pairs);
  mints.replaceChildren(...group.mints.map(mintCard));
}

function groupButton(group) {
  const item = document.createElement("li");
  const button = document.createElement("button");
  button.type = "button";
  button.className = "symbol";
  button.dataset.symbol = group.symbol;
  button.append(
    textNode("span", group.symbol.toUpperCase()),
    textNode("span", format.format(group.mints.length) + " mints"),
  );
  button.addEventListener("click", () => showGroup(group));
  item.append(button);
  return item;
}

function showMatches(groups) {
  const query = filters.value.trim();
  const normalized = query.toLowerCase();
  const matches = groups.filter((group) =>
    group.symbol.toLowerCase().includes(normalized) ||
    group.mints.some((mint) => mint.address === query),
  );
  const visible = matches.slice(0, maxShown);
  const status = visible.length < matches.length
    ? format.format(visible.length) + " of " + format.format(matches.length) + " shown"
    : format.format(matches.length) + (matches.length === 1 ? " match" : " matches");
  element("match-count").textContent = status;
  list.replaceChildren(...visible.map(groupButton));
  showGroup(visible.find((group) => group.symbol === selected) || visible[0]);
}

async function loadSnapshot() {
  try {
    const response = await fetch("snapshot.json");
    if (!response.ok) throw new Error("Missing snapshot");
    const snapshot = await response.json();
    element("symbol-count").textContent = format.format(snapshot.symbol_count);
    element("collision-count").textContent = format.format(snapshot.collision_count);
    element("cross-pairs").textContent = format.format(snapshot.cross_mint_pairs);
    const timestamp = new Date(snapshot.observed_utc);
    const dateFormat = new Intl.DateTimeFormat("en-US", {
      dateStyle: "medium", timeStyle: "short", timeZone: "UTC",
    });
    element("observed").textContent = "Registry snapshot · " + dateFormat.format(timestamp) + " UTC";
    element("source-digest").textContent = "Source SHA-256 " + snapshot.source_sha256;
    if (snapshot.solana_verification) {
      const verification = snapshot.solana_verification;
      mintStatuses = verification.statuses;
      const note = element("verification-method");
      note.textContent =
        "The marked addresses were checked with Solana mainnet’s read-only " +
        "getMultipleAccounts method at finalized slot " + format.format(verification.slot) + ".";
      note.hidden = false;
    }
    element("explorer").hidden = false;
    filters.addEventListener("input", () => showMatches(snapshot.collisions));
    showMatches(snapshot.collisions);
  } catch (error) {
    element("observed").textContent = "Snapshot unavailable";
    element("load-error").hidden = false;
  }
}

loadSnapshot();
