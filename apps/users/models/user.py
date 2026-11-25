from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Адміністратор системи"
        MODERATOR = "moderator", "Модератор бази знань"
        OPERATOR = "operator", "Оператор завантаження"

    role = models.CharField("Роль у системі", max_length=20, choices=Role.choices, default=Role.MODERATOR)
    department = models.CharField("Підрозділ / Відділ", max_length=150, blank=True)
    can_approve_confidential = models.BooleanField(
        "Дозвіл на модерацію ДСК",
        default=False,
        help_text="Дозволяє переглядати та затверджувати документи з грифом ДСК"
    )

    class Meta:
        verbose_name = "Користувач"
        verbose_name_plural = "Користувачі"

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
