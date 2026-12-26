"use strict";
const fs = require("node:fs");
const path = require("node:path");
const {createHash} = require("node:crypto");
const manifest = require("./academy-corpus-148.json");
const earlier = [...require("./academy-corpus-146.json"), ...require("./academy-corpus-147.json")];
const places = [...earlier, ...manifest.places];
const alphabet = " abcdefghijklmnopqrstuvwxyzæøå.,?!-0123456789";
const normalize = text => Array.from(text.normalize("NFC").toLowerCase().replace(/\s+/g," "),
  c => alphabet.includes(c) ? c : " ").join("");

function read(root, row) {
  const raw = fs.readFileSync(path.join(root, row.path));
  const hash = createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");
  if (hash !== row.sha) throw Error("Source mismatch: "+row.path);
  return raw.toString("utf8");
}

// Only the introductory paragraph of each numbered teaching chapter.
function chapters(source) {
  return source.split(/^## /m).slice(1).filter(s => /^\d+\./.test(s))
    .map(s => s.split(/\r?\n/).slice(1).find(line => line.trim())?.trim())
    .map(s => {
      if (!s || s.length < 50 || /^(\*\*|#|Øvelse|Eksempel)/.test(s)) throw Error("Unexpected chapter");
      return s;
    });
}

function load() {
  const {HISTORY_GO_ROOT:hg, AHA_ROOT:aha} = process.env;
  if (!hg || !aha) throw Error("Set HISTORY_GO_ROOT and AHA_ROOT for training and evaluation");
  const groups = {train:require("./academy-sources-144.json")[1].lines.map(normalize),
    original:[], extra:[], fresh:[]};
  const ids = new Set(), texts = new Set();
  for (const [i,row] of places.entries()) {
    const {id,desc} = JSON.parse(read(hg,row));
    const text = normalize(desc);
    const key = text.replace(/[^a-zæøå0-9]+/g," ").trim();
    if (!id || !key || ids.has(id) || texts.has(key)) throw Error("Duplicate or empty: "+row.path);
    ids.add(id);
    texts.add(key);
    const split = i < 40 ? "original" : i < earlier.length ? "extra" : "fresh";
    groups[row.test ? split : "train"].push(text);
  }
  const lessons = manifest.lessons.flatMap(x => chapters(read(aha,x))).map(normalize);
  if (lessons.length !== 58) throw Error("Check teaching chapters");
  groups.train.push(...lessons);
  return groups;
}
module.exports = {load, normalize, alphabet, places, chapters};
