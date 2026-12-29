import { Service, computed, signal } from '@angular/core';

/**
 * Who is using the application: for now, whoever has the access code.
 *
 * The code stays in memory, so a script on the page cannot find it in the
 * browser's storage, and reloading the page asks for it again. The profile
 * `auth/oidc` replaces this with the organisation's sign-in.
 */
@Service()
export class Session {
  private readonly held = signal('');

  /** The access code, empty when nobody is signed in. */
  readonly code = this.held.asReadonly();

  /** Whether someone is signed in. */
  readonly open = computed(() => this.held() !== '');

  /**
   * Remember a code that the service accepted.
   *
   * @param code The access code.
   */
  start(code: string): void {
    this.held.set(code);
  }

  /** Forget the code. */
  close(): void {
    this.held.set('');
  }
}
