/**
 * 打赏弹窗组件
 * 显示打赏二维码，支持微信和支付宝切换
 */
export default function donationModal() {
  return {
    showModal: false,
    paymentMethod: 'wechat',

    init() {
      this.$nextTick(() => {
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
      document.body.style.overflow = 'hidden';
    },

    closeModal() {
      this.showModal = false;
      document.body.style.overflow = '';
    },

    selectPayment(method) {
      this.paymentMethod = method;
    }
  };
}
