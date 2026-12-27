import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

const products = [
  {
    id: "tractor-rotavator",
    name: "Tractor + Rotavator",
    price: "₹1,000",
    unit: "hour",
    image:
      "https://images.pexels.com/photos/2255801/pexels-photo-2255801.jpeg?auto=compress&cs=tinysrgb&w=1200",
    alt: "Agricultural tractor working in a field",
    description: "A familiar pair for preparing land for the season ahead.",
    number: "01",
  },
  {
    id: "seed-drill",
    name: "Seed Drill",
    price: "₹900",
    unit: "acre",
    image:
      "https://images.unsplash.com/photo-1560493676-04071c5f467b?auto=format&fit=crop&w=1200&q=85",
    alt: "Rows of crops growing in an agricultural field",
    description: "Equipment rental for sowing work across your fields.",
    number: "02",
  },
  {
    id: "combine-harvester",
    name: "Combine Harvester",
    price: "₹2,000",
    unit: "acre",
    image:
      "https://images.unsplash.com/photo-1499529112087-3cb3b73cec95?auto=format&fit=crop&w=1200&q=85",
    alt: "Golden crop field ready for harvest",
    description: "Harvesting equipment for the busy end of the season.",
    number: "03",
  },
];

function Icon({ name, size = 18 }) {
  const paths = {
    arrowUpRight: (
      <>
        <path d="M7 17 17 7" />
        <path d="M7 7h10v10" />
      </>
    ),
    arrowRight: (
      <>
        <path d="M5 12h14" />
        <path d="m13 6 6 6-6 6" />
      </>
    ),
    arrowDown: (
      <>
        <path d="M12 5v14" />
        <path d="m6 13 6 6 6-6" />
      </>
    ),
    sprout: (
      <>
        <path d="M7 20h10" />
        <path d="M12 20V10" />
        <path d="M12 10C8 10 5 7 5 3c4 0 7 3 7 7Z" />
        <path d="M12 14c4 0 7-3 7-7-4 0-7 3-7 7Z" />
      </>
    ),
    menu: (
      <>
        <path d="M4 7h16" />
        <path d="M4 12h16" />
        <path d="M4 17h16" />
      </>
    ),
    close: (
      <>
        <path d="m6 6 12 12" />
        <path d="M18 6 6 18" />
      </>
    ),
  };

  return (
    <svg
      aria-hidden="true"
      fill="none"
      height={size}
      viewBox="0 0 24 24"
      width={size}
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth="1.8"
    >
      {paths[name]}
    </svg>
  );
}

export default function LandingPage() {
  const [scrolled, setScrolled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [activeSection, setActiveSection] = useState("home");

  useEffect(() => {
    const updateScroll = () => setScrolled(window.scrollY > 24);
    updateScroll();
    window.addEventListener("scroll", updateScroll, { passive: true });
    return () => window.removeEventListener("scroll", updateScroll);
  }, []);

  useEffect(() => {
    // Scroll-triggered reveals + active nav link spy
    const targets = document.querySelectorAll(".dharti-public [data-reveal]");
    const sections = document.querySelectorAll(".dharti-public section[id]");
    if (typeof IntersectionObserver === "undefined") {
      targets.forEach((el) => el.classList.add("is-visible"));
      return undefined;
    }
    const revealObs = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            revealObs.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: "0px 0px -40px 0px" },
    );
    targets.forEach((el) => revealObs.observe(el));

    const navObs = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting && entry.target.id) {
            setActiveSection(entry.target.id);
          }
        });
      },
      { rootMargin: "-40% 0px -50% 0px" },
    );
    sections.forEach((el) => navObs.observe(el));

    return () => {
      revealObs.disconnect();
      navObs.disconnect();
    };
  }, []);

  const closeMenu = () => setMenuOpen(false);
  const navClass = (id) => `nav-link${activeSection === id ? " active" : ""}`;
  const mNavClass = (id) => `mobile-nav-link${activeSection === id ? " active" : ""}`;

  return (
    <div className="dharti-public">
      <header className={`site-header ${scrolled ? "" : "header-over-hero"}`}>
        <div className="header-inner">
          <Link className="brand" to="/" aria-label="Dharti Agri Rentals home">
            <span className="brand-mark" aria-hidden="true">d.</span>
            <span className="brand-copy">
              <strong>dharti</strong>
              <small>AGRI RENTALS</small>
            </span>
          </Link>

          <nav className="desktop-nav" aria-label="Main navigation">
            <a className={navClass("home")} href="#home">Home</a>
            <a className={navClass("story")} href="#story">About Us</a>
            <a className={navClass("equipment")} href="#equipment">Products &amp; Services</a>
            <a className={navClass("contact")} href="#contact">Contact Us</a>
          </nav>

          <Link className="header-cta" to="/login">
            Staff login <Icon name="arrowUpRight" size={15} />
          </Link>

          <button
            className="menu-toggle"
            type="button"
            aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((open) => !open)}
          >
            <Icon name={menuOpen ? "close" : "menu"} size={23} />
          </button>
        </div>

        {menuOpen && (
          <nav className="mobile-nav" aria-label="Mobile navigation">
            <a className={mNavClass("home")} href="#home" onClick={closeMenu}>
              Home <Icon name="arrowUpRight" size={17} />
            </a>
            <a className={mNavClass("story")} href="#story" onClick={closeMenu}>
              About Us <Icon name="arrowUpRight" size={17} />
            </a>
            <a className={mNavClass("equipment")} href="#equipment" onClick={closeMenu}>
              Products &amp; Services <Icon name="arrowUpRight" size={17} />
            </a>
            <a className={mNavClass("contact")} href="#contact" onClick={closeMenu}>
              Contact Us <Icon name="arrowUpRight" size={17} />
            </a>
            <Link className="mobile-nav-cta" to="/login" onClick={closeMenu}>
              Staff login <Icon name="arrowUpRight" size={16} />
            </Link>
          </nav>
        )}
      </header>

      <main>
        <section className="home-hero" id="home">
          <div className="hero-image" aria-hidden="true" />
          <div className="hero-shade" aria-hidden="true" />
          <div className="hero-content page-width">
            <div className="hero-kicker">
              <span className="kicker-line" />
              FARMING, WITH ROOM TO GROW
            </div>
            <h1>
              Your land.
              <br />
              Our machines.
              <br />
              <em>Better harvests.</em>
            </h1>
            <p className="hero-description">
              Reliable agricultural equipment rentals that help farmers work
              smarter, save time and grow better.
            </p>
            <div className="hero-actions">
              <a className="button button-lime" href="#equipment">
                Explore our equipment <Icon name="arrowUpRight" />
              </a>
              <Link className="button button-outline-light" to="/login">
                Staff login <Icon name="arrowRight" />
              </Link>
            </div>
            <div className="hero-bottomline">
              <span>Rooted near Indore, Madhya Pradesh</span>
              <a href="#story" aria-label="Scroll to discover Dharti Agri Rentals">
                <span>Scroll to discover</span>
                <Icon name="arrowDown" size={16} />
              </a>
            </div>
          </div>
          <div className="hero-side-note" aria-hidden="true">GROWING TOGETHER</div>
        </section>

        <section className="story-section section-pad" id="story">
          <div className="page-width story-grid">
            <div className="story-image-wrap" data-reveal="image">
              <div className="story-image-frame">
                <img
                  className="story-image"
                  src="https://images.unsplash.com/photo-1560493676-04071c5f467b?auto=format&fit=crop&w=1400&q=85"
                  alt="Cultivated farmland near the beginning of a growing season"
                  loading="lazy"
                />
              </div>
              <span className="image-caption">A little more within reach.</span>
            </div>
            <div className="story-copy" data-reveal="" style={{ "--reveal-delay": "120ms" }}>
              <span className="eyebrow"><Icon name="sprout" size={14} /> A practical way forward</span>
              <h2>Good tools make hard work <em>go further.</em></h2>
              <p>
                Farming asks a lot of the people who do it. Dharti Agri Rentals
                helps make agricultural equipment available to farming
                communities near Indore, without making ownership the only way
                forward.
              </p>
              <p>
                We bring farmers and the equipment they need closer together,
                with rentals for field preparation, sowing and harvest.
              </p>
              <div className="story-mission-vision">
                <div>
                  <span>Our mission</span>
                  <p>Make reliable agricultural machinery easier to access through rentals.</p>
                </div>
                <div>
                  <span>Our vision</span>
                  <p>Build a connected rental ecosystem that supports farming communities.</p>
                </div>
              </div>
              <a className="text-link" href="#equipment">
                See our equipment <Icon name="arrowUpRight" size={16} />
              </a>
            </div>
          </div>
        </section>

        <section className="reach-strip" aria-label="Service area">
          <div className="page-width reach-inner" data-reveal="">
            <p>Local knowledge.<br /><em>Made for farming communities.</em></p>
            <div className="reach-figure">
              <strong>40</strong>
              <span>villages served<br />near Indore</span>
            </div>
            <a href="#story" className="round-link" aria-label="Read about our service area">
              <Icon name="arrowUpRight" size={21} />
            </a>
          </div>
        </section>

        <section className="equipment-preview section-pad" id="equipment">
          <div className="page-width">
            <div className="section-heading-row" data-reveal="">
              <div>
                <span className="eyebrow">The right tool, for the right work</span>
                <h2>Equipment for <em>every season.</em></h2>
              </div>
              <a className="text-link" href="#equipment">
                See all equipment <Icon name="arrowUpRight" size={16} />
              </a>
            </div>

            <div className="product-preview-grid">
              {products.map((product, index) => (
                <article
                  className={`preview-card preview-card-${index + 1}`}
                  key={product.id}
                  data-reveal=""
                  style={{ "--reveal-delay": `${index * 110}ms` }}
                >
                  <div className="preview-image">
                    <img src={product.image} alt={product.alt} loading="lazy" />
                    <span className="preview-index">{product.number}</span>
                    <span className="preview-arrow"><Icon name="arrowUpRight" size={18} /></span>
                  </div>
                  <div className="preview-card-info">
                    <div>
                      <h3>{product.name}</h3>
                      <p>{product.description}</p>
                    </div>
                    <strong>{product.price}<small> / {product.unit}</small></strong>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section className="home-belief" id="contact">
          <div className="belief-image" aria-hidden="true" />
          <div className="belief-shade" aria-hidden="true" />
          <div className="page-width belief-copy" data-reveal="">
            <span className="eyebrow">A better way to get the work done</span>
            <h2>Let ownership be a choice.<br /><em>Not a barrier.</em></h2>
            <p>
              From preparing the field to bringing in the harvest, access to the
              right equipment can make the season feel more manageable.
            </p>
            <Link className="button button-lime" to="/login">
              Open staff dashboard <Icon name="arrowUpRight" />
            </Link>
          </div>
        </section>
      </main>

      <footer className="site-footer">
        <div className="footer-main">
          <div className="footer-brand-block">
            <Link className="brand footer-brand" to="/" aria-label="Dharti Agri Rentals home">
              <span className="brand-mark" aria-hidden="true">d.</span>
              <span className="brand-copy">
                <strong>dharti</strong>
                <small>AGRI RENTALS</small>
              </span>
            </Link>
            <p>
              Making agricultural equipment rental more accessible for farming
              communities near Indore.
            </p>
            <span className="footer-place">Near Indore, Madhya Pradesh, India</span>
          </div>

          <div className="footer-links">
            <div>
              <h2>Quick links</h2>
              <a href="#home">Home</a>
              <a href="#story">About us</a>
              <a href="#equipment">Products &amp; services</a>
              <a href="#contact">Contact us</a>
            </div>
            <div>
              <h2>Equipment</h2>
              {products.map((product) => (
                <a key={product.id} href="#equipment">{product.name}</a>
              ))}
            </div>
          </div>

          <div className="footer-contact">
            <span className="eyebrow">Have a question?</span>
            <h2>Let’s talk about your field.</h2>
            <Link className="footer-contact-link" to="/login">
              Open staff login <Icon name="arrowUpRight" size={16} />
            </Link>
            <p>Business phone and email have not been provided yet.</p>
          </div>
        </div>
        <div className="footer-bottom">
          <span>© {new Date().getFullYear()} Dharti Agri Rentals</span>
          <span>Supporting the hands that feed us.</span>
        </div>
      </footer>
    </div>
  );
}
