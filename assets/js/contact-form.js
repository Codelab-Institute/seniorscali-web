// The static site has no server, so the contact form opens WhatsApp or the mail app with the message filled in.
document.getElementById('contact-form').addEventListener('submit', function (e) {
  e.preventDefault();
  var f = e.target;
  var v = function (name) { return f.elements[name].value.trim(); };
  if (!v('Nombre') || !v('Mensaje')) {
    alert('Por favor escriba su nombre y su mensaje.');
    return;
  }
  var body = 'Nombre: ' + v('Nombre') +
    '\nCorreo: ' + v('Correo') +
    '\nEmpresa / Institución: ' + v('Empresa') +
    '\nTeléfono: ' + v('Telefono') +
    '\n\n' + v('Mensaje');
  if (e.submitter && e.submitter.dataset.via === 'email') {
    window.location.href = 'mailto:seniorscali@gmail.com?subject=' +
      encodeURIComponent('Contacto desde la web') + '&body=' + encodeURIComponent(body);
  } else {
    window.open('https://api.whatsapp.com/send?phone=573135449717&text=' + encodeURIComponent(body), '_blank', 'noopener');
  }
});
