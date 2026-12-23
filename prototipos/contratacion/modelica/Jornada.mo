model Jornada "El modelo del día de jornada.py, escrito aparte como ecuaciones. Tiempo en minutos"
  constant Integer B = 32 "cuartos de hora del día";
  parameter Real llegan[B] = fill(0.35, B) "grupos por minuto que llegan hasta la puerta";
  parameter Real caja[B] = fill(1, B) "manos en caja";
  parameter Real barra[B] = fill(2, B) "manos en barra";
  parameter Real puestos_barra = 3 "personas que pueden preparar a la vez";
  parameter Real cobro = 0.7 "minutos por grupo y por persona";
  parameter Real preparacion = 0.7 "minutos por pedido y por persona";
  parameter Real paciencia = 10 "minutos de espera que hacen irse al 63 % de los grupos";
  parameter Real miran = 0.5 "fracción de los grupos que decide desde la puerta";
  parameter Real azar = 1 "cuánta fila añade el azar";
  parameter Real pedidos_grupo = 1.5 "pedidos por grupo";
  parameter Real lote = 1.8 "pedidos por grupo al cuadrado entre pedidos por grupo, en promedio";
  Real G(start = 0, fixed = true) "stock: grupos en caja, formados y pagando";
  Real Q(start = 0, fixed = true) "stock: pedidos en barra";
  Real uc(start = 0) "parte ocupada de la caja";
  Real ub(start = 0) "parte ocupada de la barra";
  Real c, b, formados, espera, se_ve;
  Real entra, no_entran, abandonan, pagan, pedidos, entregan "flujos por minuto";
  Real T_no_entran(start = 0, fixed = true), T_abandonan(start = 0, fixed = true), T_pagan(start = 0, fixed = true);
  Real T_entregan(start = 0, fixed = true), T_formados(start = 0, fixed = true), T_pendientes(start = 0, fixed = true);
  discrete Integer j(start = 1, fixed = true) "cuarto de hora";
equation
  when sample(0, 15) then
    j = min(B, integer(floor(time / 15 + 0.5)) + 1);
  end when;
  c = caja[j];
  b = min(barra[j], puestos_barra);
  // lo acumulado que corresponde a cada nivel de ocupación, según Sakasegawa; aquí se resuelve al revés
  (G - c * uc) * (1 - uc) = azar * 0.625 * noEvent(max(uc, 0)) ^ sqrt(2 * (c + 1));
  (Q - b * ub) * (1 - ub) = azar * (lote + 0.25) / 2 * noEvent(max(ub, 0)) ^ sqrt(2 * (b + 1));
  pagan = c * uc / cobro;
  entregan = b * ub / preparacion;
  formados = G - c * uc;
  espera = formados / noEvent(max(pagan, 1e-9));
  se_ve = formados * cobro / c + max(Q - b * ub, 0) * preparacion / b;
  entra = llegan[j];
  no_entran = entra * miran * (1 - exp(-(se_ve / paciencia) ^ 2));
  abandonan = (1 - miran) * pagan * (espera / paciencia) ^ 2;
  pedidos = pagan * pedidos_grupo;
  der(G) = entra - no_entran - abandonan - pagan;
  der(Q) = pedidos - entregan;
  der(T_no_entran) = no_entran;
  der(T_abandonan) = abandonan;
  der(T_pagan) = pagan;
  der(T_entregan) = entregan;
  der(T_formados) = formados;
  der(T_pendientes) = Q;
end Jornada;
