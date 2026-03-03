#!/usr/bin/env node
/**
 * FD Market — Build Script
 * Reads SUPABASE_URL and SUPABASE_ANON_KEY from environment variables
 * and injects them into js/config.js before deployment.
 *
 * Works with: Netlify, Vercel, GitHub Actions, Railway, Render, or any CI.
 * Also works locally if you run: source .env && node build.js
 */

const fs = require("fs");
const path = require("path");

const SUPABASE_URL = process.env.SUPABASE_URL || "";
const SUPABASE_ANON_KEY = process.env.SUPABASE_ANON_KEY || "";

if (!SUPABASE_URL || !SUPABASE_ANON_KEY) {
  console.error("❌ Error: SUPABASE_URL and SUPABASE_ANON_KEY must be set as environment variables.");
  console.error("   Netlify/Vercel: Add them in your project's Environment Variables settings.");
  console.error("   Locally: export SUPABASE_URL=... && export SUPABASE_ANON_KEY=... && node build.js");
  process.exit(1);
}

const configPath = path.join(__dirname, "js", "config.js");
let config = fs.readFileSync(configPath, "utf8");

config = config
  .replace("%%SUPABASE_URL%%", SUPABASE_URL)
  .replace("%%SUPABASE_ANON_KEY%%", SUPABASE_ANON_KEY);

fs.writeFileSync(configPath, config, "utf8");

console.log("✅ config.js updated with environment variables.");
console.log(`   SUPABASE_URL      = ${SUPABASE_URL.replace(/^(https:\/\/[a-z0-9]{6})[a-z0-9]+/, '$1***')}`);
console.log(`   SUPABASE_ANON_KEY = ${"*".repeat(20)}...`);
