// ============================================================
// FD Market - Authentication Helpers
// ============================================================

import supabase from './supabase.js';

export async function signIn(email, password) {
  const { data, error } = await supabase.auth.signInWithPassword({ email, password });
  if (error) throw error;
  return data;
}

export async function signOut() {
  const { error } = await supabase.auth.signOut();
  if (error) throw error;
}

export async function getSession() {
  const { data: { session } } = await supabase.auth.getSession();
  return session;
}

export async function getUser() {
  const { data: { user } } = await supabase.auth.getUser();
  return user;
}

// Guard: redirect to login if not authenticated
export async function requireAuth(redirectTo = '/pages/admin-login.html') {
  const session = await getSession();
  if (!session) {
    window.location.href = redirectTo;
    return null;
  }
  return session;
}

// Guard: redirect to dashboard if already authenticated
export async function requireGuest(redirectTo = '/pages/admin-dashboard.html') {
  const session = await getSession();
  if (session) {
    window.location.href = redirectTo;
    return null;
  }
  return true;
}
