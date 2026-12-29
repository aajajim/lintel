import { HttpClient, HttpErrorResponse, HttpHeaders } from '@angular/common/http';
import { Service, inject } from '@angular/core';
import { Observable } from 'rxjs';
import type { components } from './schema';

/** An item, as the service sends it. */
export type Item = components['schemas']['ItemOut'];

/** What the service needs to create an item. */
export type NewItem = components['schemas']['NewItem'];

/**
 * The one place that calls our service. Its types come from the service's own
 * schema: after a change there, run `npm run api`.
 */
@Service()
export class Api {
  private readonly http = inject(HttpClient);

  /**
   * List the items, oldest first.
   *
   * @param code An access code to try, in place of the session's.
   * @returns The items.
   */
  items(code?: string): Observable<Item[]> {
    const headers = code ? new HttpHeaders({ Authorization: `Bearer ${code}` }) : undefined;
    return this.http.get<Item[]>('/api/items', { headers });
  }

  /**
   * Create an item.
   *
   * @param item What to create.
   * @returns The item as it was stored.
   */
  createItem(item: NewItem): Observable<Item> {
    return this.http.post<Item>('/api/items', item);
  }
}

/**
 * Say why a request failed, in words for the person using the screen.
 *
 * @param error What the request threw.
 * @returns The service's own reason when it gave one.
 */
export function reason(error: unknown): string {
  if (error instanceof HttpErrorResponse) {
    const detail = (error.error as { detail?: unknown } | null)?.detail;
    if (error.status >= 400 && error.status < 500 && typeof detail === 'string') {
      return detail;
    }
  }
  return 'The service does not answer. Try again in a moment.';
}
