// myapp/static/myapp/js/versatileimagefield_override_live_preview.js
document.addEventListener("DOMContentLoaded", function () {
  // We look for each .versatileimagefield container in the admin
  const vimageFields = document.querySelectorAll(".versatileimagefield");
  vimageFields.forEach((container) => {
    // The file input is inside a ".sizedimage-mod.new-upload" div
    const fileInput = container.querySelector(
      ".sizedimage-mod.new-upload input[type=file]"
    );
    // The preview <img> has class .sizedimage-preview
    const previewImg = container.querySelector(".sizedimage-preview");

    if (fileInput && previewImg) {
      fileInput.addEventListener("change", function (e) {
        if (!this.files || !this.files.length) return;
        const file = this.files[0];
        const reader = new FileReader();
        reader.onload = (ev) => {
          previewImg.src = ev.target.result; // Update the preview
        };
        reader.readAsDataURL(file);
      });
    }
  });
});
