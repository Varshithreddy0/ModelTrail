"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, Database, Activity, Layers, Menu, X } from "lucide-react";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const pathname = usePathname();

  const navigation = [
    { name: "Overview", href: "/", icon: LayoutDashboard },
    { name: "Datasets", href: "/datasets", icon: Database },
    { name: "Experiments", href: "/experiments", icon: Activity },
    { name: "Model Registry", href: "/models", icon: Layers },
  ];


  const closeMobileMenu = () => setMobileMenuOpen(false);

  return (
    <div className="min-h-screen bg-[var(--background)] flex flex-col w-full">
      {/* Top Navigation */}
      <header className="sticky top-0 z-50 w-full border-b border-border bg-[#080D1C]/90 backdrop-blur-md supports-[backdrop-filter]:bg-[#080D1C]/75 transition-colors">
        <div className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">

            {/* Left side: Logo & Desktop Nav */}
            <div className="flex items-center gap-8 h-full">
              {/* Logo */}
              <Link href="/" className="flex items-center gap-2 group shrink-0" onClick={closeMobileMenu}>
                <div className="w-8 h-8 rounded bg-primary flex items-center justify-center text-white font-bold transition-transform group-hover:scale-105">
                  N
                </div>
                <span className="text-lg font-bold tracking-tight text-text-primary">
                  ModelTrail
                </span>
              </Link>

              {/* Desktop Navigation */}
              <nav className="hidden md:flex items-center gap-6 h-full">
                {navigation.map((item) => {
                  const isActive = pathname === item.href || (item.href !== "/" && pathname?.startsWith(item.href));
                  return (
                    <Link
                      key={item.name}
                      href={item.href}
                      className={`relative flex items-center gap-2 h-full px-1 text-sm font-medium transition-colors ${isActive
                          ? "text-text-primary"
                          : "text-text-secondary hover:text-text-primary"
                        }`}
                    >
                      <item.icon className={`h-4 w-4 ${isActive ? "text-primary" : "text-text-muted"}`} />
                      {item.name}
                      {isActive && (
                        <span className="absolute bottom-0 left-0 w-full h-[2px] bg-primary rounded-t-md" />
                      )}
                    </Link>
                  );
                })}
              </nav>
            </div>

            {/* Right side: System Status & Mobile Menu Toggle */}
            <div className="flex items-center gap-4">
              <div className="hidden sm:flex items-center gap-2 text-xs font-medium text-text-secondary bg-surface border border-border px-3 py-1.5 rounded-full shadow-sm">
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-success opacity-75"></span>
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-success"></span>
                </span>
                System Online
              </div>

              {/* Mobile menu button */}
              <button
                className="md:hidden p-2 text-text-secondary hover:text-text-primary focus:outline-none rounded-md hover:bg-surface-elevated transition-colors"
                onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              >
                {mobileMenuOpen ? <X size={24} /> : <Menu size={24} />}
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Mobile Navigation Menu */}
      {mobileMenuOpen && (
        <div className="md:hidden border-b border-border bg-[#080D1C] w-full">
          <div className="px-2 pt-2 pb-3 space-y-1">
            {navigation.map((item) => {
              const isActive = pathname === item.href || (item.href !== "/" && pathname?.startsWith(item.href));
              return (
                <Link
                  key={item.name}
                  href={item.href}
                  onClick={closeMobileMenu}
                  className={`flex items-center gap-3 px-3 py-2.5 rounded-md text-base font-medium transition-colors ${isActive
                      ? "bg-primary/10 text-primary"
                      : "text-text-secondary hover:text-text-primary hover:bg-surface-elevated"
                    }`}
                >
                  <item.icon className={`h-5 w-5 ${isActive ? "text-primary" : "text-text-muted"}`} />
                  {item.name}
                </Link>
              );
            })}
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 w-full box-border flex flex-col">
        <main className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 flex-1 box-border">
          {children}
        </main>
      </div>
    </div>
  );
}
