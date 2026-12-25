% octave-cli --eval "FAM='MODIS'; LOTE='ent/MODIS_0'; correr"
pkg load image
addpath(['m/' FAM]); addpath('shim');
global ENM RELLENO
S = load([LOTE '.mat']); K = size(S.MIR,3);
ALE = cell(K,1); VRP = NaN(K,1); NP = zeros(K,1); DL = NaN(K,1); MASC_IGUAL = -ones(K,1); t0 = tic;
for k = 1:K
  mir = double(S.MIR(:,:,k)); tir = double(S.TIR(:,:,k));
  a = MIROVA_VIIRS750_hotspot_detection(mir, tir, double(S.BOX(:,:,k)), S.DAY(k), S.SG(k));
  a = a(:); ALE{k} = a;
  if ~isempty(a)
    RELLENO = S.RELLENO(:,:,k); ENM = [];
    [VRP(k), NP(k), DL(k)] = MIROVA_VIIRS750_VRP(mir, a);
    MASC_IGUAL(k) = isequaln(ENM, S.ENM(:,:,k));
  end
end
printf('%s: %d escenas, %d con alerta, %.0f s\n', LOTE, K, sum(NP>0), toc(t0));
save('-v7', strrep([LOTE '_sal.mat'],'ent/','sal/'), 'ALE','VRP','NP','DL','MASC_IGUAL');
