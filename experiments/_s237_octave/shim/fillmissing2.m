function B = fillmissing2(A, metodo)
% NO es el de MATLAB: Octave no lo trae. Guarda la matriz enmascarada que arma el .m original (lo que decide el .m)
% y devuelve el relleno que calculó el port. El relleno mismo está anclado a MATLAB R2026b (paquetes O2 y O2-375).
  global ENM RELLENO
  if ~strcmp(metodo, 'linear'), error('metodo inesperado'); end
  ENM = A; B = RELLENO;
end
