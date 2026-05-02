/**
 * 打赏弹窗组件
 * 显示打赏二维码，支持微信和支付宝切换
 */
export default function donationModal() {
  return {
    showModal: false,
    paymentMethod: 'wechat',
    amount: '',
    nickname: '',
    message: '',
    isSubmitting: false,
    showSuccess: false,
    showError: false,
    errorMessage: '',
    articleId: null,

    init() {
      this.$nextTick(() => {
        const container = this.$el;
        if (container && container.dataset.articleId) {
          this.articleId = container.dataset.articleId;
        }

        const wechatQrcode = document.querySelector('[data-wechat-qrcode]');
        const alipayQrcode = document.querySelector('[data-alipay-qrcode]');
        
        if (wechatQrcode && !alipayQrcode) {
          this.paymentMethod = 'wechat';
        } else if (!wechatQrcode && alipayQrcode) {
          this.paymentMethod = 'alipay';
        }
      });
    },

    openModal() {
      this.showModal = true;
      this.showSuccess = false;
      this.showError = false;
      document.body.style.overflow = 'hidden';
    },

    closeModal() {
      this.showModal = false;
      this.showSuccess = false;
      this.showError = false;
      document.body.style.overflow = '';
      this.resetForm();
    },

    resetForm() {
      this.amount = '';
      this.nickname = '';
      this.message = '';
      this.isSubmitting = false;
      this.errorMessage = '';
    },

    selectPayment(method) {
      this.paymentMethod = method;
    },

    async submitDonation() {
      if (this.isSubmitting) {
        return;
      }

      this.isSubmitting = true;
      this.showError = false;

      try {
        const csrfToken = this.getCsrfToken();

        if (!csrfToken) {
          console.error('CSRF token not found');
          this.errorMessage = '无法获取安全令牌，请刷新页面重试';
          this.showError = true;
          this.isSubmitting = false;
          return;
        }

        const payload = {
          article_id: this.articleId || null,
          method: this.paymentMethod,
        };

        if (this.amount && parseFloat(this.amount) > 0) {
          payload.amount = parseFloat(this.amount);
        }
        if (this.nickname && this.nickname.trim()) {
          payload.nickname = this.nickname.trim();
        }
        if (this.message && this.message.trim()) {
          payload.message = this.message.trim();
        }

        const response = await fetch('/donation/create', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
          },
          body: JSON.stringify(payload),
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.error || '提交失败，请重试');
        }

        if (data.success) {
          this.showSuccess = true;
        } else {
          throw new Error(data.error || '提交失败，请重试');
        }

      } catch (error) {
        console.error('Error submitting donation:', error);
        this.errorMessage = error.message || '提交失败，请重试';
        this.showError = true;
      } finally {
        this.isSubmitting = false;
      }
    },

    getCsrfToken() {
      const name = 'csrftoken';
      let cookieValue = null;
      if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
          const cookie = cookies[i].trim();
          if (cookie.substring(0, name.length + 1) === (name + '=')) {
            cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
            break;
          }
        }
      }
      return cookieValue;
    },
  };
}
