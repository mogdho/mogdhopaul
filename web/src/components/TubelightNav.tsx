// Tubelight Navbar from 21st.dev (ayushmxxn/tubelight-navbar), kept as written: a "lamp" with a soft glow
// springs to the tab you pick (framer-motion layoutId). Adapted only to this site: plain <a> links instead
// of Next.js Link, the site's own CSS classes and colours instead of Tailwind, and it sits in the header
// on wide screens and as a bar at the bottom of the screen on phones, with icons.
import React, { useEffect, useState } from "react";
import { motion, MotionConfig } from "framer-motion";
import { Home, User, Camera, Briefcase, Sparkles, BookOpen, type LucideIcon } from "lucide-react";

const ICONS: Record<string, LucideIcon> = { Home, About: User, Photos: Camera, Projects: Briefcase, Services: Sparkles, Blog: BookOpen };

interface NavItem { name: string; url: string }
interface NavBarProps { items: NavItem[]; current: string }

export function NavBar({ items, current }: NavBarProps) {
  const [activeTab, setActiveTab] = useState(current);
  const [isMobile, setIsMobile] = useState(false);

  useEffect(() => {
    const handleResize = () => setIsMobile(window.innerWidth < 768);
    handleResize();
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <div className="tubelight-nav" data-mobile={isMobile ? "" : undefined} data-react-nav>
        <div className="tubelight-nav__bar">
          {items.map((item) => {
            const Icon = ICONS[item.name] ?? Home;
            const isActive = activeTab === item.name;
            return (
              <a
                key={item.name}
                href={item.url}
                onClick={() => setActiveTab(item.name)}
                className={"tubelight-nav__link" + (isActive ? " is-active" : "")}
                aria-current={item.name === current ? "page" : undefined}
              >
                <span className="tubelight-nav__text">{item.name}</span>
                <span className="tubelight-nav__icon" aria-hidden="true"><Icon size={18} strokeWidth={2.5} /></span>
                {isActive && (
                  <motion.div
                    layoutId="lamp"
                    className="tubelight-nav__lamp"
                    initial={false}
                    transition={{ type: "spring", stiffness: 300, damping: 30 }}
                  >
                    <div className="tubelight-nav__glow">
                      <div /><div /><div />
                    </div>
                  </motion.div>
                )}
              </a>
            );
          })}
        </div>
      </div>
    </MotionConfig>
  );
}
