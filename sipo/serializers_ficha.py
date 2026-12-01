from rest_framework import serializers

from sipo.models_ficha import SipoFichaIngreso
from sipo.services.ficha_labels import resolve_catalog_label
from sipo.services.fichas import (
    _is_supervisor,
    accion_aprobar_label,
    user_can_aprobar_ficha,
    user_can_editar_ficha,
    user_can_eliminar_ficha,
    user_can_rechazar_ficha,
    user_can_retroceder_ficha,
)

FICHA_DETAIL_RRHH_FIELDS = (
    'razon_social_id',
    'razon_social_nombre',
    'obra',
    'centro_costo_id',
    'centro_costo_nombre',
    'correo_jefe_directo',
    'correo_admin_obra',
    'jefe_user_id',
    'jefe_nombre',
    'jefe_correo',
    'cuenta_gasto',
    'dias_contrato',
    'aprobado_jefe_por',
    'aprobado_jefe_at',
    'aprobado_admin_por',
    'aprobado_admin_at',
    'aprobado_rrhh_por',
    'aprobado_rrhh_at',
    'rechazo_comentario',
    'rechazo_por',
    'rechazo_at',
)


class SipoFichaIngresoListSerializer(serializers.ModelSerializer):
    nombre_colaborador = serializers.CharField(read_only=True)
    centro_costo = serializers.SerializerMethodField()
    razon_social = serializers.CharField(source='razon_social_nombre', read_only=True)
    estado_label = serializers.CharField(read_only=True)
    can_aprobar = serializers.SerializerMethodField()
    can_rechazar = serializers.SerializerMethodField()
    can_editar = serializers.SerializerMethodField()
    can_retroceder = serializers.SerializerMethodField()
    can_eliminar = serializers.SerializerMethodField()
    accion_aprobar_label = serializers.SerializerMethodField()

    class Meta:
        model = SipoFichaIngreso
        fields = (
            'id',
            'rut',
            'nombre_colaborador',
            'centro_costo',
            'centro_costo_id',
            'centro_costo_nombre',
            'razon_social',
            'razon_social_id',
            'razon_social_nombre',
            'fecha_ingreso',
            'cargo',
            'estado',
            'estado_label',
            'can_aprobar',
            'can_rechazar',
            'can_editar',
            'can_retroceder',
            'can_eliminar',
            'accion_aprobar_label',
            'correo_jefe_directo',
            'correo_admin_obra',
            'correo_colaborador',
            'creado_por',
            'created_at',
        )

    def get_centro_costo(self, obj):
        if obj.centro_costo_nombre and obj.centro_costo_id:
            return f'{obj.centro_costo_id} — {obj.centro_costo_nombre}'
        return obj.centro_costo_nombre or obj.centro_costo_id or ''

    def get_can_aprobar(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        if not user:
            return False
        return user_can_aprobar_ficha(obj, user)

    def get_can_rechazar(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        if not user:
            return False
        return user_can_rechazar_ficha(obj, user)

    def get_can_editar(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        return user_can_editar_ficha(obj, user)

    def get_can_retroceder(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        if not user:
            return False
        return user_can_retroceder_ficha(obj, user)

    def get_can_eliminar(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        if not user:
            return False
        return user_can_eliminar_ficha(obj, user)

    def get_accion_aprobar_label(self, obj):
        return accion_aprobar_label(obj.estado)


class SipoFichaIngresoDetailSerializer(serializers.ModelSerializer):
    nombre_colaborador = serializers.CharField(read_only=True)
    estado_label = serializers.CharField(read_only=True)
    can_aprobar = serializers.SerializerMethodField()
    can_rechazar = serializers.SerializerMethodField()
    can_editar = serializers.SerializerMethodField()
    can_retroceder = serializers.SerializerMethodField()
    can_eliminar = serializers.SerializerMethodField()
    accion_aprobar_label = serializers.SerializerMethodField()
    afp = serializers.SerializerMethodField()
    isapre_fonasa = serializers.SerializerMethodField()
    estado_civil = serializers.SerializerMethodField()
    banco = serializers.SerializerMethodField()
    horario = serializers.CharField(allow_null=True, required=False)
    horario_label = serializers.SerializerMethodField()
    doc_domicilio_url = serializers.SerializerMethodField()
    doc_titulo_url = serializers.SerializerMethodField()
    doc_afp_url = serializers.SerializerMethodField()
    doc_salud_url = serializers.SerializerMethodField()
    doc_cedula_url = serializers.SerializerMethodField()

    class Meta:
        model = SipoFichaIngreso
        fields = (
            'id',
            'razon_social_id',
            'razon_social_nombre',
            'obra',
            'centro_costo_id',
            'centro_costo_nombre',
            'cargo',
            'fecha_ingreso',
            'correo_jefe_directo',
            'correo_admin_obra',
            'correo_colaborador',
            'jefe_user_id',
            'jefe_nombre',
            'jefe_correo',
            'nombres',
            'apellido_paterno',
            'apellido_materno',
            'nombre_colaborador',
            'rut',
            'tratamiento',
            'genero',
            'afp',
            'isapre_fonasa',
            'jubilado',
            'estado_civil',
            'edad',
            'fecha_nacimiento',
            'pais_nacimiento',
            'region_nacimiento',
            'nacionalidad',
            'nacionalidad_ext',
            'telefono',
            'domicilio',
            'villa',
            'numero_direccion',
            'num_depto',
            'region',
            'ciudad',
            'comuna',
            'email_personal',
            'banco',
            'metodo_pago',
            'numero_cuenta',
            'emergencia_nombre',
            'emergencia_parentesco',
            'emergencia_telefono',
            'talla_overol',
            'numero_calzado',
            'sueldo_liquido',
            'dias_contrato',
            'cuenta_gasto',
            'tipo_contrato',
            'termino_contrato',
            'fecha_termino_ito',
            'tipo_jornada',
            'horario',
            'horario_label',
            'observaciones',
            'doc_domicilio',
            'doc_titulo',
            'doc_afp',
            'doc_salud',
            'doc_cedula',
            'doc_domicilio_url',
            'doc_titulo_url',
            'doc_afp_url',
            'doc_salud_url',
            'doc_cedula_url',
            'estado',
            'estado_label',
            'can_aprobar',
            'can_rechazar',
            'can_editar',
            'can_retroceder',
            'can_eliminar',
            'accion_aprobar_label',
            'aprobado_jefe_por',
            'aprobado_jefe_at',
            'aprobado_admin_por',
            'aprobado_admin_at',
            'aprobado_rrhh_por',
            'aprobado_rrhh_at',
            'rechazo_comentario',
            'rechazo_por',
            'rechazo_at',
            'creado_por',
            'creado_por_id',
            'created_at',
            'updated_at',
        )

    def get_can_aprobar(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        if not user:
            return False
        return user_can_aprobar_ficha(obj, user)

    def get_can_rechazar(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        if not user:
            return False
        return user_can_rechazar_ficha(obj, user)

    def get_can_editar(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        return user_can_editar_ficha(obj, user)

    def get_can_retroceder(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        if not user:
            return False
        return user_can_retroceder_ficha(obj, user)

    def get_can_eliminar(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        if not user:
            return False
        return user_can_eliminar_ficha(obj, user)

    def get_accion_aprobar_label(self, obj):
        return accion_aprobar_label(obj.estado)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        if user and _is_supervisor(user):
            for key in FICHA_DETAIL_RRHH_FIELDS:
                data.pop(key, None)
            data['vista_supervisor'] = True
        return data

    def get_afp(self, obj):
        return resolve_catalog_label('afp', obj.afp)

    def get_isapre_fonasa(self, obj):
        return resolve_catalog_label('isapre_fonasa', obj.isapre_fonasa)

    def get_estado_civil(self, obj):
        return resolve_catalog_label('estado_civil', obj.estado_civil)

    def get_banco(self, obj):
        return resolve_catalog_label('banco', obj.banco)

    def get_horario_label(self, obj):
        return resolve_catalog_label('horario', obj.horario)

    def _adjunto_api_url(self, obj, doc_type: str):
        field_map = {
            'domicilio': obj.doc_domicilio,
            'titulo': obj.doc_titulo,
            'afp': obj.doc_afp,
            'salud': obj.doc_salud,
            'cedula': obj.doc_cedula,
        }
        field = field_map.get(doc_type)
        if not field:
            return None
        request = self.context.get('request')
        path = f'/api/sipo/fichas/{obj.id}/adjuntos/{doc_type}/'
        if request:
            return request.build_absolute_uri(path)
        return path

    def get_doc_domicilio_url(self, obj):
        return self._adjunto_api_url(obj, 'domicilio')

    def get_doc_titulo_url(self, obj):
        return self._adjunto_api_url(obj, 'titulo')

    def get_doc_afp_url(self, obj):
        return self._adjunto_api_url(obj, 'afp')

    def get_doc_salud_url(self, obj):
        return self._adjunto_api_url(obj, 'salud')

    def get_doc_cedula_url(self, obj):
        return self._adjunto_api_url(obj, 'cedula')


class SipoFichaRsCcWriteSerializer(serializers.Serializer):
    """Valida coherencia RS↔CC y segregación Grupo 2 en create/update ficha."""

    razon_social_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    centro_costo_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    external_code_pais = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def validate(self, attrs):
        from sipo.services.pais_segregation import (
            assert_create_only_grupo2,
            validate_razon_social_centro_costo,
        )

        base = self.context.get('ficha')
        rs = attrs.get('razon_social_id')
        cc = attrs.get('centro_costo_id')
        if rs is None and base is not None:
            rs = getattr(base, 'razon_social_id', None)
        if cc is None and base is not None:
            cc = getattr(base, 'centro_costo_id', None)
        rs = (rs or '').strip()
        cc = (cc or '').strip()
        if not rs or not cc:
            return attrs

        # Alta nueva: solo Grupo 2. En edición se respeta el país enviado / de la ficha.
        if base is None:
            attrs['external_code_pais'] = assert_create_only_grupo2(
                attrs.get('external_code_pais')
            )

        validate_razon_social_centro_costo(
            razon_social_id=rs,
            centro_costo_id=cc,
            external_code_pais=attrs.get('external_code_pais'),
        )
        return attrs


def _ficha_req_char(max_length=255):
    return serializers.CharField(
        max_length=max_length, required=True, allow_blank=False, allow_null=False
    )


def _ficha_opt_char(max_length=255):
    return serializers.CharField(
        max_length=max_length, required=False, allow_blank=True, allow_null=True
    )


FICHA_REQUIRED_TEXT_FIELDS = (
    'razon_social_id',
    'obra',
    'centro_costo_id',
    'centro_costo_nombre',
    'cargo',
    'fecha_ingreso',
    'correo_jefe_directo',
    'correo_admin_obra',
    'correo_colaborador',
    'jefe_user_id',
    'jefe_nombre',
    'nombres',
    'apellido_paterno',
    'apellido_materno',
    'rut',
    'genero',
    'tratamiento',
    'fecha_nacimiento',
    'edad',
    'nacionalidad',
    'pais_nacimiento',
    'region_nacimiento',
    'afp',
    'isapre_fonasa',
    'estado_civil',
    'telefono',
    'domicilio',
    'numero_direccion',
    'region',
    'ciudad',
    'comuna',
    'email_personal',
    'metodo_pago',
    'banco',
    'numero_cuenta',
    'sueldo_liquido',
    'cuenta_gasto',
    'tipo_contrato',
    'horario',
)


class SipoFichaIngresoWriteSerializer(serializers.Serializer):
    """Validación estricta de campos obligatorios de ficha de ingreso."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.context.get('solo_supervisor'):
            return
        for name in (
            'razon_social_id', 'obra', 'centro_costo_id', 'centro_costo_nombre',
            'correo_jefe_directo', 'correo_admin_obra', 'jefe_user_id', 'jefe_nombre',
            'cuenta_gasto',
        ):
            field = self.fields.get(name)
            if field is None:
                continue
            field.required = False
            field.allow_blank = True
            field.allow_null = True

    razon_social_id = _ficha_req_char(50)
    obra = _ficha_req_char(255)
    centro_costo_id = _ficha_req_char(100)
    centro_costo_nombre = _ficha_req_char(255)
    cargo = _ficha_req_char(255)
    fecha_ingreso = serializers.CharField(required=True, allow_blank=False, allow_null=False)
    correo_jefe_directo = serializers.EmailField(required=True, allow_blank=False, allow_null=False)
    correo_admin_obra = serializers.EmailField(required=True, allow_blank=False, allow_null=False)
    correo_colaborador = serializers.EmailField(required=True, allow_blank=False, allow_null=False)
    jefe_user_id = _ficha_req_char(50)
    jefe_nombre = _ficha_req_char(255)
    jefe_correo = _ficha_opt_char(150)
    nombres = _ficha_opt_char(150)
    apellido_paterno = _ficha_opt_char(100)
    apellido_materno = _ficha_opt_char(100)
    rut = _ficha_opt_char(20)
    genero = _ficha_opt_char(30)
    tratamiento = _ficha_opt_char(20)
    fecha_nacimiento = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    edad = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    nacionalidad = _ficha_opt_char(80)
    nacionalidad_ext = _ficha_opt_char(100)
    pais_nacimiento = _ficha_opt_char(100)
    region_nacimiento = _ficha_opt_char(100)
    afp = _ficha_opt_char(100)
    isapre_fonasa = _ficha_opt_char(100)
    jubilado = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    estado_civil = _ficha_opt_char(50)
    telefono = _ficha_opt_char(30)
    domicilio = _ficha_opt_char(255)
    numero_direccion = _ficha_opt_char(30)
    villa = _ficha_opt_char(150)
    num_depto = _ficha_opt_char(30)
    region = _ficha_opt_char(100)
    ciudad = _ficha_opt_char(100)
    comuna = _ficha_opt_char(100)
    email_personal = serializers.EmailField(required=False, allow_blank=True, allow_null=True)
    metodo_pago = _ficha_opt_char(50)
    banco = _ficha_opt_char(100)
    numero_cuenta = _ficha_opt_char(50)
    # Para la inducción de seguridad (IRL). Opcionales aquí; el portal de la persona los exige al enviar.
    emergencia_nombre = _ficha_opt_char(150)
    emergencia_parentesco = _ficha_opt_char(50)
    emergencia_telefono = _ficha_opt_char(30)
    talla_overol = _ficha_opt_char(10)
    numero_calzado = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    sueldo_liquido = serializers.CharField(required=True, allow_blank=False, allow_null=False)
    cuenta_gasto = _ficha_req_char(150)
    tipo_contrato = _ficha_req_char(50)
    termino_contrato = _ficha_opt_char(255)
    fecha_termino_ito = _ficha_opt_char(30)
    horario = _ficha_req_char(120)
    observaciones = _ficha_opt_char(2000)
    external_code_pais = _ficha_opt_char(50)

    def validate(self, attrs):
        from rest_framework.exceptions import ValidationError

        errors = {}
        solo_rrhh = bool(self.context.get('solo_rrhh'))
        solo_supervisor = bool(self.context.get('solo_supervisor'))
        personales = {
            'nombres', 'apellido_paterno', 'apellido_materno', 'rut', 'genero',
            'tratamiento', 'fecha_nacimiento', 'edad', 'nacionalidad',
            'pais_nacimiento', 'region_nacimiento', 'afp', 'isapre_fonasa',
            'estado_civil', 'telefono', 'domicilio', 'numero_direccion',
            'region', 'ciudad', 'comuna', 'email_personal', 'metodo_pago',
            'banco', 'numero_cuenta',
        }
        rrhh = {
            'razon_social_id', 'obra', 'centro_costo_id', 'centro_costo_nombre',
            'correo_jefe_directo', 'correo_admin_obra', 'jefe_user_id', 'jefe_nombre',
            'cuenta_gasto',
        }
        omitir = set()
        if solo_supervisor:
            omitir = personales | rrhh
        elif solo_rrhh:
            omitir = set(personales)
        for key, value in list(attrs.items()):
            if isinstance(value, str):
                stripped = value.strip()
                attrs[key] = stripped
                if key in FICHA_REQUIRED_TEXT_FIELDS and key not in omitir and stripped == '':
                    errors[key] = ['Este campo no puede estar vacío ni contener solo espacios.']

        campos = [key for key in FICHA_REQUIRED_TEXT_FIELDS if key not in omitir]
        for key in campos:
            val = attrs.get(key)
            if val is None or (isinstance(val, str) and val.strip() == ''):
                errors[key] = ['Este campo es obligatorio.']

        jub = attrs.get('jubilado')
        if not solo_rrhh and not solo_supervisor and (
            jub is None or (isinstance(jub, str) and jub.strip() == '')
        ):
            errors['jubilado'] = ['Este campo es obligatorio.']

        nac = (attrs.get('nacionalidad') or '').strip()
        if nac in ('Extranjero', 'Extranjero-Definitiva'):
            if not (attrs.get('nacionalidad_ext') or '').strip():
                errors['nacionalidad_ext'] = ['Debe indicar la nacionalidad extranjera.']

        tipo = (attrs.get('tipo_contrato') or '').strip()
        if tipo == 'Plazo Fijo':
            if not (attrs.get('termino_contrato') or '').strip():
                errors['termino_contrato'] = ['Debe indicar la fecha término plazo fijo.']
        elif tipo == 'Obra o Faena':
            if not (attrs.get('termino_contrato') or '').strip():
                errors['termino_contrato'] = ['Debe indicar el HITO.']
            if not (attrs.get('fecha_termino_ito') or '').strip():
                errors['fecha_termino_ito'] = ['Debe indicar la fecha de término HITO.']

        from sipo.constants import SUELDO_LIQUIDO_MINIMO
        from sipo.services.candidato_validaciones import parse_sueldo

        liquido = parse_sueldo(attrs.get('sueldo_liquido'))
        if not (solo_supervisor and not str(attrs.get('sueldo_liquido') or '').strip()) and liquido < SUELDO_LIQUIDO_MINIMO:
            fmt = f'{SUELDO_LIQUIDO_MINIMO:,}'.replace(',', '.')
            errors['sueldo_liquido'] = [
                f'El sueldo líquido no puede ser menor a ${fmt} CLP.'
            ]

        from sipo.services.ficha_induccion import CAMPOS_INDUCCION, normalizar_campo_induccion

        for campo in CAMPOS_INDUCCION:
            if campo in attrs:
                _, error = normalizar_campo_induccion(campo, attrs.get(campo))
                if error:
                    errors[campo] = [error]

        if errors:
            raise ValidationError(errors)
        return attrs
