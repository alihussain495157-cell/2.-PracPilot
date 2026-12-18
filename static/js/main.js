document.addEventListener("DOMContentLoaded", () => {

    const alerts = document.querySelectorAll(".alert");

    alerts.forEach((alert) => {

        setTimeout(() => {
            alert.style.transition = "opacity 0.4s";
            alert.style.opacity = "0";

            setTimeout(() => {
                alert.remove();
            }, 400);

        }, 4000);

    });

});
