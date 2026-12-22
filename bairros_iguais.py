"""Nomes que são o mesmo bairro. Cada linha: nome que fica | nomes que entram nele. Conferido em 22/12/2026 por ruas em comum e distância.
Ficam separados de propósito os que têm número diferente (I, II...) e os vizinhos que são bairros próprios ou que ficaram em dúvida: Carlos Lourenço, Três Marias, Via Norte, Maracanã, Boa Vista, Aparecida, São Martinho, Palmeiras."""
IGUAIS='''
Jardim Novo Campos Elíseos|Jardim Novos Cps Elíseos|Jardim N Campos Elíseos
Jardim Campos Elíseos|Jd, Campos Elíseos
Vila São Bernardo|São Bernardo|São Bernado|Parque São Bernardo
Vila Padre Anchieta|Conjunto Habitacional Padre Anchieta|Conjunto Residencial Padre Anchieta|Conjunto Residencial Padre Anchiet|Padre Anchieta|Padre Achieta|Vila P Anchieta
DIC I|DIC 1|DIC I (conjunto Habitacional Monsenhor Luiz Fernan|DIC I (conjunto Habitacional Monsenhor Luiz Fernando Abreu
DIC II|DIC 2|DIC II (conjunto Habitacional Professor Antônio Me|DIC II (conj Habitacional Doutor Antônio Mendonca de Barro
DIC III|DIC 3
DIC IV|DIC 4
DIC V|DIC 5
DIC VI|DIC 6
Jardim Proença|Proença|Jardim Proença I
Jardim Chapadão|Chapadão
Vila Georgina|Vila Georgia
Jardim Santa Genebra II|Jardim Santa Genebra 2
Nova Aparecida|Vila Nova Aparecida|Parque Nova Aparecida|Jardim Nova Aparecida
Jardim São Fernando|Jardim S Fernando
Chácara Três Marias|Chácara Tres Marias
Três Marias|Tres Marias
Parque Valença II|Parque Valença 2
Chácaras Campos dos Amarais|Campos Amarais|dos Amarais
Jardim Dom Bosco|Dom Bosco
Conjunto Habitacional Parque Itajaí|C Habitacional P Itajai|Conjunto Habitacional Parque Itajai
Jardim Campo Belo II|Campo Belo 2
Bairro das Palmeiras|Palmeiras
Vila Proost de Souza|Prost de Souza
Jardim Antônio Von Zuben|Jardim Anton Von Zuben|Jardim Antônio Von Zurben
Jardim Professora Tarcília|Jardim Profa Tarcília
Alphaville Campinas|Loteamento Alphaville Campinas
Jardim São Pedro de Viracopos|Jardim São Pedro|Jardim S P Viracopos
Jardim Aeroporto Viracopos|Jardim Aeroporto Viracop
Anhanguera|Anhangueira
Vila Campos Sales|Campos Sales
Jardim Aeronave de Viracopos|Jardim Aeronave
Vila Palácios|Vila Palacio
Residencial Mauro Marcondes|Conjunto Mauro Marcondes
Conjunto Habitacional Parque da Floresta|Parque Floresta
Jardim Novo Cambuí|Novo Cambuci
Jardim Míriam Moreira da Costa|Jardim Miria Moreira Costa|Jardim Myrian Moreira da Costa|Jardim Miria Moreira Cos
Jardim Itaguaçu II|Itaguaçu II
Jardim Guarani|Guarani
Vila Perseu Leite de Barros|Vila Perseu L Barros
Recanto dos Dourados|Rec dos Dourados
Residencial Bela Aliança|Bela Aliança
Jardim Rossin|Jardim Rossim|Jardim Rossim N°63
Jardim São Bento|Vila São Bento
Jardim Adhemar de Barros|Jardim Ademar de Barros
Jardim Santa Maria II|Jardim Santa Maria 2
Núcleo Residencial Boa Vista|Núcleo Habitacional Boa Vista
Núcleo Residencial Vila Boa Vista IV|Residencial Boa Vista
Jardim Tropical|Parque Tropical
Jardim Bom Sucesso|Bom Sucesso
Jardim Francisca|Vila Francisca
Centro|Center
Jardim Monte Cristo e Parque Oziel|Jardim Monte Cristo/parque Oziel|Jardim Monte Cristo|Monte Cristo|Parque Oziel|Oziel
Loteamento Chácaras Vale das Garças|Loteamento Chácaras Vale das Garcas|Vale das Garcas
Jardim Rosália|Jardim Rosalia|Rosalia
Jardim Rosália II|Jardim Rosalia II
Jardim Rosália IV|Jardim Rosalia IV
Núcleo Residencial Padre Josimo|Residencial Padre Josimo
Cidade Satélite Íris|Jardim Satélite Íris|Satélite Íris|Jardim Satélite|Satélite Íris 1|Jardim Sat Íris|Sat Íris
Cidade Satélite Íris III|Satélite Íris III|Cidade Satélite Íris 3
Vila Aeroporto|Vila Aeroporto I|Vila Aero Aeroporto
Taquaral|Bairro Taquaral|Taqural
Jardim Itatinga|Itatinga|Bairro Itatinga
Nova Sousas|Jardim Nova Souzas
Campina Grande|Jardim Campina Grande
Jardim Ipiranga|Parque Ipiranga
Caminhos de San Conrado|Caminhos de São Conrado|Loteamento Caminhos de San Conrado|Loteamento Caminhos de São Conrado
Conjunto Residencial Iapi|Vila Iapi
Jardim Maria Eugênia|Jardim Maria Eugenia|Vila Maria Eugenia
Parque Real|Jardim Novo Real Parque
Bairro do Fogueteiro|Fogueteiro
Jardim Nossa Senhora Auxiliadora|Jardim Nossa Senhora Auxilia|Jardim Nossa Senhora Auxiliado|Nossa Senhora Auxiliadora
Parque Residencial Burato|Residencial Burato
Jardim Santa Marcelina|Santa Marcelina
Bairro Macuco|Macuco
Parque São Quirino|São Quirino
Vila San Martin|Jardim San Martins
Loteamento Residencial Barão do Café|Residencial Barão do Café
Loteamento Chácaras Gargantilhas|Chácara Gargantilha|Gargantilha
Loteamento Residencial Campina Verde|Residencial Campina Verde
Vila Olímpia|Conjunto Habitacional Residencial Olímpia
Bonfim|Bomfim
Jardim Guanabara|Guanabara
Parque Rural Fazenda Santa Cândida|Parque Rural Fazenda Santa Can|Santa Cândida
Jardim Nova Europa|Nova Europa
Jardim Santana|Santana
Mansões Santo Antônio|Mansoes Santo Antônio|M Santo Antônio
Parque Cidade Campinas|Parque Cidade de Campina
Terminal Intermodal de Cargas|Terminal Intermodal
Conjunto Residencial Souza Queiroz|Conjunto Residencial S Queiroz|Jardim Souza Queiro
Residencial Colina das Nascentes|Colinas da Nascente|Residencial Colinas das Nascentes|Jardim Colinas Nascente
Alto Cidade Universitária|Alto Cid Universidade|Alto Cid Universidad
Residencial Campo Florido|Campo Florido
Gleba B|Jardim Gleba B
Cambuí|Jardim Cambuí
Jardim do Lago II|Jardim do Lago 2|Jardim do Lado II
Jardim Ipaussurama|Jardim Ipaussurma
Jardim Santa Lúcia|Santa Lúcia
Vila Padre Manoel da Nóbrega|V P Manoel Nóbrega|Vila Padre Manoel da
Barão Geraldo|Área B Geraldo
Parque Industrias|Parque das Industiras
Vila Miguel Vicente Cury|Vila Miguel Vicente
Parque Santa Bárbara|Parque Santa Barbara|Parque Santa Barbar
Conjunto Residencial Parque São Bento|Parque São Bento
Jardim Boa Esperança|Jardim Boa Esperanca|Boa Esperanca
Vila Ipê|Vila Ype
Chácara Santa Letícia|Chácara Santa Leticia|Parque S Leticia
Parque Vista Alegre|Vista Alegre
Vila Colúmbia|Vila Columbia|Vila Colombia
Jardim Bassoli|Bassoli
Jardim Ouro Preto|Ouro Preto
Alphaville Dom Pedro III|Alphaville Dom Pedro 3
Conjunto Habitacional Campinas H|Conjunto Habitacional Campinas
Vila Dona Ninoca|Vila Ninoca
Residencial Fazenda Lagoa|Parque Fazenda Lagoa|Fazenda Lagoa
Loteamento e Arruamento Telesp|Jardim Telesp
Vila Holândia|Vila Holandia|Vila Holanda
Vila José Iório|Vila José Iorio|Vila Iorio
Chácara da República|Chácara da Republica|Chácara da Republic|Republica
Jardim do Vovô|Jardim do Vovo|Chácara do Vovo|Chácara do Vovo Ref Agraria
Carlos Gomes|Distrito Carlos Gomes
Parque Xangrilá|Parque Xangrila|Xangrila
Jardim Alto Belém|Alto Belem|Jardim Alto Belem
Residencial Città Di Firenze|Residencial Citta Di Firenze|Residencial Cidade Firenze
Residencial Villa Garden|Villa Garden
Jardim Bom Retiro|Bom Retiro
Chácaras Cruzeiro do Sul|Cruzeiro do Sul|Chácara Cruzeiro do Sul
Loteamento Vila Lafayette Álvaro|Loteamento Vila Lafayette Alvaro|Vila Lafayete Alvaro
Residencial Moradas do Valle|Moradas do Valle
Chácara de Recreio Santa Fé|Chácara de Recreio Santa Fe|Chácaras Santa Fe
Piracambaia|Bairro Piracambaia
Jardim Nova Abolição|Jardim Nova Ambolicao
Loteamento Solar Campinas|Solar Campinas
Chácara Recanto da Colina Verde|Chácara Rec Colina Verde|Chácaras Recanto da Colina Verde|Chácara Recanto Campina Verde
Jardim Amazonas|Vila Amazonas
Parque Prado|Loteamento Chácara Prado
Vila Brandina|Brandina
Conjunto Habitacional Vida Nova|Vida Nova
Jardim Campo Belo|Campo Belo
Colônia Tozan|Colonia Tozan|Bairro Colonia Tozan
Núcleo Residencial Princesa D'oeste|Princesa D'oeste
'''
MAPA={a:l.split('|')[0] for l in IGUAIS.strip().split('\n') for a in l.split('|')[1:]}
