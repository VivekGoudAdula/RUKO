import type { ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';

/**
 * Clean full-bleed hero section with /bg.png background, top-left green wordmark,
 * top-right Sign in pill, centered headline, and Create account CTA.
 */
export function HeroSection(): ReactElement {
  const { t } = useTranslation('landing');
  const { t: tNav } = useTranslation('navigation');

  return (
    <section
      className="relative min-h-[560px] sm:min-h-[660px] lg:min-h-[740px] flex flex-col justify-between bg-cover bg-center bg-no-repeat border-b border-border overflow-hidden"
      style={{ backgroundImage: "url('/bg.png')" }}
    >
      {/* Subtle readability wash over center while keeping perimeter imagery crisp */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-gradient-to-b from-white/25 via-transparent to-transparent"
      />

      <header className="relative z-10 mx-auto w-full max-w-[1280px] px-4 sm:px-6 lg:px-8 pt-5 flex items-center justify-between gap-4">
        <Link
          to="/"
          aria-label="RUKO Home"
          className="inline-flex items-center min-h-[44px] rounded-md px-1"
        >
          <span className="font-display text-2xl sm:text-3xl font-extrabold tracking-tight text-[#064e3b]">
            ruko.
          </span>
        </Link>

        <Link
          to="/login"
          className="min-h-[42px] inline-flex items-center justify-center rounded-full border border-slate-300 bg-white/95 px-6 py-2 text-sm font-semibold text-slate-900 shadow-xs hover:bg-white transition-colors"
        >
          {tNav('links.login', { defaultValue: 'Sign in' })}
        </Link>
      </header>

      <div className="relative z-10 flex-1 flex flex-col items-center justify-center px-4 sm:px-6 pb-24 sm:pb-32 pt-8 text-center">
        <div className="max-w-2xl space-y-6">
          <h1 className="font-display text-3xl sm:text-5xl lg:text-[52px] font-extrabold tracking-tight text-slate-900 leading-[1.12]">
            {t('hero.title')}
          </h1>

          <div className="flex justify-center">
            <Link
              to="/register"
              className="min-h-[48px] inline-flex items-center justify-center rounded-full bg-[#064e3b] hover:bg-[#053e2f] px-8 py-3 text-base font-semibold text-white shadow-sm transition-colors"
            >
              {tNav('links.register', { defaultValue: 'Create account' })}
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
