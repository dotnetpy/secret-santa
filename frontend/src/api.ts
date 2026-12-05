/** Small typed wrapper around fetch for the /api routes. Errors carry the backend's error code. */

export type Lang = "it" | "pt" | "en";
export type Role = "admin" | "person";

export interface Me {
  role: Role;
  name: string;
  lang: Lang | null;
}

export interface DrawRef {
  id: string;
  name: string;
  emoji: string;
}

export interface Person {
  id: string;
  name: string;
  username: string;
  phone: string | null;
  lang: Lang;
  login_sent_at: string | null;
  draws: DrawRef[];
}

export interface PersonWithPassword {
  person: Person;
  password: string;
}

export interface PersonInput {
  name: string;
  phone: string;
  lang: Lang;
}

export interface DrawSummary {
  id: string;
  name: string;
  emoji: string;
  color: string;
  budget: string | null;
  /** ISO date, e.g. "2026-12-24". */
  exchange_date: string | null;
  drawn_at: string | null;
  member_count: number;
}

export interface Member {
  person_id: string;
  name: string;
  username: string;
  seen: boolean;
  notified_at: string | null;
}

export interface DrawDetail extends DrawSummary {
  members: Member[];
}

export interface DrawInput {
  name: string;
  emoji: string;
  color: string;
  budget: string | null;
  exchange_date: string | null;
}

export interface MyDraw {
  id: string;
  name: string;
  emoji: string;
  color: string;
  budget: string | null;
  exchange_date: string | null;
  drawn: boolean;
  seen: boolean;
  my_wishlist: string;
  /** Gift ideas of the person I'm buying for; null while the draw is a draft. */
  match_wishlist: string | null;
}

export interface Message {
  text: string;
  /** WhatsApp link with the text prefilled; null when the person has no phone. */
  whatsapp_url: string | null;
}

export interface MemberMessage extends Message {
  person_id: string;
  name: string;
  notified_at: string | null;
}

/** `code` is a key under `errors.*` in the locale files. */
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
  ) {
    super(code);
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      credentials: "same-origin",
    });
  } catch {
    throw new ApiError(0, "network");
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    const detail = data?.detail;
    // 422: Pydantic validation errors come as a list; the form only needs to know the input was invalid.
    throw new ApiError(response.status, typeof detail === "string" ? detail : response.status === 422 ? "invalid" : "unknown");
  }
  return response.status === 204 ? (undefined as T) : ((await response.json()) as T);
}

export const api = {
  me: () => request<Me>("GET", "/me"),
  login: (username: string, password: string) => request<Me>("POST", "/auth/login", { username, password }),
  logout: () => request<void>("POST", "/auth/logout"),

  people: () => request<Person[]>("GET", "/admin/people"),
  createPerson: (input: PersonInput) => request<PersonWithPassword>("POST", "/admin/people", input),
  updatePerson: (id: string, input: Partial<PersonInput>) => request<Person>("PATCH", `/admin/people/${id}`, input),
  deletePerson: (id: string) => request<void>("DELETE", `/admin/people/${id}`),
  resetPassword: (id: string) => request<PersonWithPassword>("POST", `/admin/people/${id}/password`),
  credentials: (id: string) => request<{ username: string; password: string }>("GET", `/admin/people/${id}/credentials`),
  loginMessage: (id: string) => request<Message>("GET", `/admin/people/${id}/login-message`),
  setLoginSent: (id: string, sent: boolean) => request<Person>(sent ? "POST" : "DELETE", `/admin/people/${id}/login-sent`),

  draws: () => request<DrawSummary[]>("GET", "/admin/draws"),
  draw: (id: string) => request<DrawDetail>("GET", `/admin/draws/${id}`),
  createDraw: (input: DrawInput) => request<DrawDetail>("POST", "/admin/draws", input),
  updateDraw: (id: string, input: Partial<DrawInput>) => request<DrawDetail>("PATCH", `/admin/draws/${id}`, input),
  deleteDraw: (id: string) => request<void>("DELETE", `/admin/draws/${id}`),
  addMembers: (id: string, personIds: string[]) =>
    request<DrawDetail>("POST", `/admin/draws/${id}/members`, { person_ids: personIds }),
  removeMember: (id: string, personId: string) => request<DrawDetail>("DELETE", `/admin/draws/${id}/members/${personId}`),
  runDraw: (id: string) => request<DrawDetail>("POST", `/admin/draws/${id}/run`),
  drawMessages: (id: string) => request<MemberMessage[]>("GET", `/admin/draws/${id}/messages`),
  setNotified: (id: string, personId: string, sent: boolean) =>
    request<DrawDetail>(sent ? "POST" : "DELETE", `/admin/draws/${id}/members/${personId}/notified`),

  myDraws: () => request<MyDraw[]>("GET", "/my/draws"),
  saveWishlist: (drawId: string, wishlist: string) => request<void>("PUT", `/my/draws/${drawId}/wishlist`, { wishlist }),
  /** The match's name only ever arrives as this image. Returns an object URL; revoke it when done. */
  matchImage: async (drawId: string, lang: string): Promise<string> => {
    let response: Response;
    try {
      response = await fetch(`/api/my/draws/${drawId}/match/image?lang=${encodeURIComponent(lang)}`, {
        credentials: "same-origin",
        cache: "no-store",
      });
    } catch {
      throw new ApiError(0, "network");
    }
    if (!response.ok) {
      const data = await response.json().catch(() => null);
      throw new ApiError(response.status, typeof data?.detail === "string" ? data.detail : "unknown");
    }
    return URL.createObjectURL(await response.blob());
  },
};
