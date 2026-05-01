/**
 * 文章目录 (TOC) 组件
 * 功能：
 * - 从 Markdown 标题生成可折叠目录
 * - 滚动高亮当前阅读位置
 * - 点击锚点平滑跳转
 * - 移动端适配（悬浮按钮 + 抽屉）
 */

export default (options = {}) => ({
  isOpen: true,
  isMobileDrawerOpen: false,
  activeHeadings: [],
  currentHeadingId: null,
  headingElements: [],
  observer: null,
  tocLinks: [],
  readingProgress: 0,

  init() {
    this.isOpen = options.defaultOpen !== false;
    
    this.$nextTick(() => {
      this.initHeadings();
      this.initScrollObserver();
      this.initTocLinks();
    });

    window.addEventListener('resize', this.handleResize.bind(this));
  },

  destroy() {
    if (this.observer) {
      this.observer.disconnect();
    }
    window.removeEventListener('resize', this.handleResize.bind(this));
  },

  initHeadings() {
    const contentSelector = options.contentSelector || '.article.prose';
    const content = document.querySelector(contentSelector);
    if (!content) return;

    this.headingElements = Array.from(
      content.querySelectorAll('h1, h2, h3, h4, h5, h6')
    ).filter(h => h.id);

    if (this.headingElements.length === 0) {
      this.$el.style.display = 'none';
    }
  },

  initTocLinks() {
    this.tocLinks = Array.from(this.$el.querySelectorAll('.toc-nav a[href^="#"]'));
    
    this.tocLinks.forEach(link => {
      link.addEventListener('click', (e) => {
        e.preventDefault();
        const targetId = link.getAttribute('href').slice(1);
        this.scrollToHeading(targetId);
        
        if (window.innerWidth < 1024) {
          this.isMobileDrawerOpen = false;
        }
      });
    });
  },

  scrollToHeading(headingId) {
    const heading = document.getElementById(headingId);
    if (!heading) return;

    const headerOffset = options.headerOffset || 80;
    const elementPosition = heading.getBoundingClientRect().top;
    const offsetPosition = elementPosition + window.pageYOffset - headerOffset;

    window.scrollTo({
      top: offsetPosition,
      behavior: 'smooth'
    });
  },

  initScrollObserver() {
    if (!('IntersectionObserver' in window)) {
      this.initScrollFallback();
      return;
    }

    const observerOptions = {
      rootMargin: '-40% 0px -60% 0px',
      threshold: 0
    };

    this.observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          this.setActiveHeading(entry.target.id);
        }
      });
    }, observerOptions);

    this.headingElements.forEach(heading => {
      this.observer.observe(heading);
    });

    this.initReadingProgress();
  },

  initScrollFallback() {
    let ticking = false;
    
    const handleScroll = () => {
      if (!ticking) {
        requestAnimationFrame(() => {
          this.updateActiveHeading();
          this.updateReadingProgress();
          ticking = false;
        });
        ticking = true;
      }
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    this.updateActiveHeading();
  },

  updateActiveHeading() {
    const scrollPosition = window.scrollY + 200;
    let currentHeading = null;

    for (let i = this.headingElements.length - 1; i >= 0; i--) {
      const heading = this.headingElements[i];
      if (heading.offsetTop <= scrollPosition) {
        currentHeading = heading;
        break;
      }
    }

    if (currentHeading) {
      this.setActiveHeading(currentHeading.id);
    }
  },

  setActiveHeading(headingId) {
    if (this.currentHeadingId === headingId) return;
    
    this.currentHeadingId = headingId;
    
    this.tocLinks.forEach(link => {
      const href = link.getAttribute('href');
      const isActive = href === '#' + headingId;
      
      if (isActive) {
        link.classList.add('toc-active');
        link.scrollIntoView({ block: 'nearest', inline: 'nearest' });
      } else {
        link.classList.remove('toc-active');
      }
    });
  },

  initReadingProgress() {
    window.addEventListener('scroll', () => {
      requestAnimationFrame(() => {
        this.updateReadingProgress();
      });
    }, { passive: true });
    
    this.updateReadingProgress();
  },

  updateReadingProgress() {
    const scrollTop = window.scrollY;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    
    if (docHeight > 0) {
      this.readingProgress = Math.min(100, Math.max(0, (scrollTop / docHeight) * 100));
    }
  },

  toggleToc() {
    this.isOpen = !this.isOpen;
  },

  toggleMobileDrawer() {
    this.isMobileDrawerOpen = !this.isMobileDrawerOpen;
    
    if (this.isMobileDrawerOpen) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = '';
    }
  },

  handleResize() {
    if (window.innerWidth >= 1024 && this.isMobileDrawerOpen) {
      this.isMobileDrawerOpen = false;
      document.body.style.overflow = '';
    }
  },

  closeOnEsc(event) {
    if (event.key === 'Escape' && this.isMobileDrawerOpen) {
      this.toggleMobileDrawer();
    }
  }
});
