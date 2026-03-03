// ============================================================
// FD Market - Supabase Configuration
// Values are injected at runtime by server.py from your .env file
// Do NOT hardcode credentials here.
// ============================================================

const SUPABASE_URL = '%%SUPABASE_URL%%';
const SUPABASE_ANON_KEY = '%%SUPABASE_ANON_KEY%%';

// ── Admin access control ──────────────────────────────────────
// Add any email addresses that should have admin dashboard access.
// Customers who sign up through auth.html will NOT be on this list.
const ADMIN_EMAILS = [
  'admin@fdmarket.com',
  // Add more admin emails here
];
