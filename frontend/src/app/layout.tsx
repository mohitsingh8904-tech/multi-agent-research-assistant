import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: "Multi-Agent Research Assistant",
  description: "AI-powered research platform using 9 specialized agents to search, analyze, fact-check, and synthesize academic and web information into professional reports.",
  keywords: ["AI", "research", "multi-agent", "RAG", "fact-checking", "LangGraph"],
};

export const viewport: Viewport = {
  themeColor: "#060b18",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className="dark" data-scroll-behavior="smooth">
      <body className={`${inter.variable} font-sans antialiased bg-[#060b18] text-slate-100`}>
        {children}
      </body>
    </html>
  );
}
