document.addEventListener('DOMContentLoaded', () => {
  const inputs = [...document.querySelectorAll('input[type=file][data-upload-limit]')]
  const validate = () => {
    const total = inputs.reduce(
      (sum, input) => sum + [...input.files].reduce((n, f) => n + f.size, 0),
      0,
    )
    for (const input of inputs) {
      const large = [...input.files].some((file) => file.size > Number(input.dataset.uploadLimit))
      input.setCustomValidity(
        large
          ? 'Choose a file up to 3 MB.'
          : total > 3.8 * 1024 * 1024
            ? 'Save fewer files at once; the total must be under 3.8 MB.'
            : '',
      )
    }
  }
  inputs.forEach((input) => input.addEventListener('change', validate))
})
