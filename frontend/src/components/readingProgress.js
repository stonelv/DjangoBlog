/**
 * 阅读进度条组件
 * 功能：
 * - 页面右侧显示垂直进度条
 * - 显示当前阅读百分比
 * - 点击可滚动到对应位置
 * - 移动端适配
 */

export default (options = {}) => ({
  progress: 0,
  isVisible: false,
  _scrollListener: null,
  progressBarWidth: options.width || 4,

  init() {
    this._scrollListener = this.handleScroll.bind(this);
    window.addEventListener('scroll', this._scrollListener, { passive: true });
    this.handleScroll();
  },

  destroy() {
    if (this._scrollListener) {
      window.removeEventListener('scroll', this._scrollListener);
    }
  },

  handleScroll() {
    const scrollTop = window.scrollY;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    
    if (docHeight > 0) {
      this.progress = Math.min(100, Math.max(0, (scrollTop / docHeight) * 100));
    }
    
    this.isVisible = scrollTop > 100;
  },

  scrollToPosition(event) {
    const rect = this.$el.getBoundingClientRect();
    const clickY = event.clientY - rect.top;
    const percentage = (clickY / rect.height) * 100;
    
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    const targetScroll = (percentage / 100) * docHeight;
    
    window.scrollTo({
      top: targetScroll,
      behavior: 'smooth'
    });
  },

  get progressPercent() {
    return Math.round(this.progress) + '%';
  },

  get isNearBottom() {
    return this.progress > 90;
  },

  get progressColor() {
    if (this.progress < 33) return 'from-blue-400 to-blue-500';
    if (this.progress < 66) return 'from-green-400 to-green-500';
    return 'from-primary-400 to-primary-500';
  }
});
