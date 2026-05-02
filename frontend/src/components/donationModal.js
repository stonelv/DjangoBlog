/**
 * 打赏弹窗组件
 * 显示打赏二维码，支持微信和支付宝切换
 * 支持交易流水号输入或上传支付凭证图片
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
    
    proofType: 'transaction_id',
    transactionId: '',
    proofImage: null,
    proofImagePreview: '',
    proofImageName: '',
    showValidationError: false,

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
      this.showValidationError = false;
      document.body.style.overflow = 'hidden';
    },

    closeModal() {
      this.showModal = false;
      this.showSuccess = false;
      this.showError = false;
      this.showValidationError = false;
      document.body.style.overflow = '';
      this.resetForm();
    },

    resetForm() {
      this.amount = '';
      this.nickname = '';
      this.message = '';
      this.transactionId = '';
      this.proofType = 'transaction_id';
      this.clearImage();
      this.isSubmitting = false;
      this.errorMessage = '';
    },

    selectPayment(method) {
      this.paymentMethod = method;
    },

    selectProofType(type) {
      this.proofType = type;
      this.showValidationError = false;
    },

    handleFileSelect(event) {
      const file = event.target.files && event.target.files[0];
      if (file) {
        this.proofImage = file;
        this.proofImageName = file.name;
        
        if (file.type.indexOf('image') === 0) {
          const reader = new FileReader();
          reader.onload = (e) => {
            this.proofImagePreview = e.target.result;
          };
          reader.readAsDataURL(file);
        }
        
        this.showValidationError = false;
      }
    },

    clearImage() {
      this.proofImage = null;
      this.proofImagePreview = '';
      this.proofImageName = '';
      
      const input = this.$refs && this.$refs.proofImageInput;
      if (input) {
        input.value = '';
      }
    },

    validateForm() {
      this.showValidationError = false;
      
      if (this.proofType === 'transaction_id') {
        if (!this.transactionId || !this.transactionId.trim()) {
          this.showValidationError = true;
          return false;
        }
      } else if (this.proofType === 'image') {
        if (!this.proofImage) {
          this.showValidationError = true;
          return false;
        }
      } else {
        this.showValidationError = true;
        return false;
      }
      
      return true;
    },

    async submitDonation() {
      if (this.isSubmitting) {
        return;
      }

      if (!this.validateForm()) {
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

        let response;
        
        if (this.proofType === 'image' && this.proofImage) {
          const formData = new FormData();
          
          formData.append('proof_type', 'image');
          formData.append('proof_image', this.proofImage);
          formData.append('method', this.paymentMethod);
          
          if (this.articleId) {
            formData.append('article_id', this.articleId);
          }
          
          if (this.amount && parseFloat(this.amount) > 0) {
            formData.append('amount', this.amount);
          }
          
          if (this.nickname && this.nickname.trim()) {
            formData.append('nickname', this.nickname.trim());
          }
          
          if (this.message && this.message.trim()) {
            formData.append('message', this.message.trim());
          }

          response = await fetch('/donation/create', {
            method: 'POST',
            headers: {
              'X-CSRFToken': csrfToken,
            },
            body: formData,
          });
        } else {
          const payload = {
            article_id: this.articleId || null,
            method: this.paymentMethod,
            proof_type: 'transaction_id',
            transaction_id: this.transactionId.trim(),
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

          response = await fetch('/donation/create', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify(payload),
          });
        }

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
