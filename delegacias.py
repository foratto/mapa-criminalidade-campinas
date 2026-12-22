"""site/delegacias.json: endereços de fonte oficial (conferidos em 22/12/2026), pontos do Overture Maps (endereço ou lugar) no sistema do mapa."""
import json,math
PF='Prefeitura';PC='Polícia Civil';B='https://conheca.campinas.sp.gov.br/pois/';PDF='https://www.policiacivil.sp.gov.br/portal/ShowProperty?nodeId=%2FdipolContent%2FUCM_071416%2F%2FidcPrimaryFile&revision=latestreleased&dID=dID%3A+98544'
L=[('1','1º Distrito Policial','Rua Sebastião de Souza, 150','Botafogo','(19) 3232-0751',-22.90412,-47.06971,0,PC,PDF),
('2','2º Distrito Policial','Rua do Servidor Municipal, s/n','Vila São Bernardo','(19) 3272-3035',-22.91673,-47.07355,0,PF,B+'348'),
('3','3º Distrito Policial','Rua Dona Anita Maier, 62','Botafogo','(19) 3241-1753',-22.89845,-47.07152,0,PF,B+'349'),
('4','4º Distrito Policial','Avenida Doutor Heitor Penteado, 2561','Taquaral','(19) 3256-4700',-22.87307,-47.0447,0,PF,B+'350'),
# o prédio da Rua Praxiteles Ferreira Neves, perto do Jardim Amazonas, não existe mais (Foratto, 22/12/2026)
('5','5º Distrito Policial','Rua Consuelo Diz Lameiro, 47','Vila Santana','(19) 3276-0992',-22.9203,-47.0718,1,PF,B+'351'),
('6','6º Distrito Policial','Rua Mogi Mirim, 1110','','(19) 3223-1300',-22.94309,-47.10002,0,PF,B+'352'),
('7','7º Distrito Policial','Avenida Professor Atílio Martini, 791','Barão Geraldo','(19) 3289-1088',-22.81997,-47.07449,0,PF,B+'353'),
('8','8º Distrito Policial','Avenida Cardeal Dom Agnello Rossi, 522','','(19) 3281-3812',-22.86093,-47.15454,0,PF,B+'354'),
('9','9º Distrito Policial','Avenida Suaçuna, 325','','(19) 3266-5737',-22.97195,-47.12831,0,PF,'https://conheca.campinas.sp.gov.br/categories/16'),
('10','10º Distrito Policial','Rua Frei José do Monte Carmelo, 211','','(19) 3237-9800',-22.91558,-47.04942,0,PF,B+'356'),
('11','11º Distrito Policial','Avenida Homero Vasconcelos de Souza Camargo, 424','','(19) 3227-5692',-22.92778,-47.12481,0,PF,B+'358'),
('12','12º Distrito Policial','Rua Maria de Almeida Magalhães, 240','Sousas','(19) 3258-2471',-22.8814,-46.96403,1,PF,B+'357'),
('M','1ª Delegacia de Defesa da Mulher','Avenida Doutor Antonio Carlos de Salles Junior, 310','Jardim Proença','(19) 3242-5003',-22.92176,-47.04327,1,PC,PDF),
('M','2ª Delegacia de Defesa da Mulher (24 horas)','Rua Ferdinando Panattoni, 590','Jardim Pauliceia','(19) 3227-0080',-22.91907,-47.10617,0,PC,PDF)]
json.dump([dict(s=s,nome=n,end=e,bairro=b,tel=t,x=round((lo+47.3)*1e4*math.cos(math.radians(22.9)),1),y=round((la+23.1)*1e4,1),aprox=a,fonte=f,url=u) for s,n,e,b,t,la,lo,a,f,u in L],open('site/delegacias.json','w'),ensure_ascii=False,separators=(',',':'))
