"""Party follow fallback and recent pulls in the home menu."""

SOCIAL_MENU = r"""
        function _LocalAccount(id) {
            return /^76561\d{12}$/.test(id) && id > '76561197960265728' && id <= '76561202255233023';
        }
        let m_localPartyFollowPending = '', m_localPartyFollowAttempted = '', m_localPartyFollowTimer = null;
        function _LocalFollowOffer() {
            const raw = _LocalPartySetting('cs2gc_follow');
            const match = /^(\d{17,20})\|(\d{17})\|(\d{1,20})\|((?:\d{1,3}\.){3}\d{1,3}):27015$/.exec(raw);
            if (!match || !_LocalAccount(match[2])) return null;
            const octets = match[4].split('.').map(Number);
            if (octets.some((n,i) => n > 255 || String(n) !== match[4].split('.')[i]) ||
                !octets[0] || octets[0] === 127 || octets[0] >= 224) return null;
            const session = _LocalPartySession();
            if (!session || !session.members || LobbyAPI.BIsHost()) return null;
            const members = session.members;
            for (let i = 0; i < Math.min(Number(members.numPlayers), 64); i++) {
                const machine = members['machine' + i];
                if (machine && machine.player0 && String(machine.player0.xuid) === match[2])
                    return {key:raw, address:match[4] + ':27015'};
            }
            return null;
        }
        function _LocalAutomaticPartyFollow() {
            const cancel = () => {
                if (m_localPartyFollowTimer !== null) $.CancelScheduled(m_localPartyFollowTimer);
                m_localPartyFollowTimer = null;
                m_localPartyFollowPending = '';
            };
            const session = _LocalPartySession();
            if (!session || LobbyAPI.BIsHost() || _LocalInMatch()) {
                cancel();
                return;
            }
            GameInterfaceAPI.ConsoleCommand('exec cs2gc_follow');
            const offer = _LocalFollowOffer();
            if (!offer) {
                cancel();
                return;
            }
            if (offer.key === m_localPartyFollowAttempted || offer.key === m_localPartyFollowPending) return;
            cancel();
            m_localPartyFollowPending = offer.key;
            m_localPartyFollowTimer = $.Schedule(15, () => {
                m_localPartyFollowTimer = null;
                if (m_localPartyFollowPending !== offer.key) return;
                m_localPartyFollowPending = '';
                const current = _LocalFollowOffer();
                if (!m_localMenuVisible || _LocalInMatch() || !current || current.key !== offer.key) return;
                m_localPartyFollowAttempted = offer.key;
                GameInterfaceAPI.ConsoleCommand('connect ' + current.address);
            });
        }
        function _LocalPartiesScreenOpen() {
            const screen = _cs2gcPartyMenu.FindChildTraverse('cs2gc-parties-screen');
            return !!screen && screen.IsValid() && !screen.__closing;
        }
        function _LocalPartiesScreenClose() {
            const screen = _cs2gcPartyMenu.FindChildTraverse('cs2gc-parties-screen');
            if (!screen || screen.__closing) return;
            screen.__closing = true;
            _LocalPartyClose(m_localPartyUi);
            screen.DeleteAsync(0);
        }
        // PARTIES opens from the left-hand button.
        function _LocalShowPartiesScreen() {
            if (_LocalInMatch() || !m_localMenuVisible || _cs2gcPartyMenu.FindChildTraverse('cs2gc-parties-screen')) return;
            _LocalHideRecentPulls(_cs2gcPartyMenu);
            const screen = $.CreatePanel('Panel', _cs2gcPartyMenu, 'cs2gc-parties-screen');
            Object.assign(screen.style, {width:'100%', height:'100%', backgroundColor:'#000000b0', zIndex:'1000'});
            screen.hittest = true;
            const card = $.CreatePanel('Panel', screen, '');
            Object.assign(card.style, {width:'760px', height:'88%', horizontalAlign:'center', verticalAlign:'center',
                flowChildren:'down', backgroundColor:'#15181dfa', borderRadius:'6px', border:'1px solid #ffffff1a'});
            const bar = $.CreatePanel('Panel', card, '');
            Object.assign(bar.style, {width:'100%', flowChildren:'right', padding:'14px 24px 0px 24px'});
            const title = _LocalWhatsNewLabel(bar, 'PARTIES', 'stratum-bold-condensed', 34, '#ffffff');
            title.style.width = 'fill-parent-flow(1)';
            _LocalPartyButton(bar, 'cs2gc-parties-close', 'CLOSE', _LocalPartiesScreenClose).style.marginRight = '0px';
            const content = $.CreatePanel('Panel', card, 'cs2gc-parties-content');
            Object.assign(content.style, {width:'100%', height:'fill-parent-flow(1)', flowChildren:'down',
                overflow:'squish scroll'});
            const parties = $.CreatePanel('Panel', content, 'cs2gc-parties-host-area');
            Object.assign(parties.style, {width:'100%', height:'fill-parent-flow(1)'});
            _LocalShowParties(parties);
        }
        function _LocalRecentPulls(home) {
            let box = _cs2gcPartyMenu.FindChildTraverse('cs2gc-home-pulls');
            const column = _cs2gcPartyMenu.FindChildTraverse('JsRightColumn');
            const intro = _cs2gcPartyMenu.FindChildInLayoutFile('IntroMovie');
            if (!home || !home.checked || _m_activeTab || !column || !column.visible || column.BHasClass('hidden') ||
                (intro && intro.visible && !intro.BIsTransparent()) ||
                _cs2gcPartyMenu.BHasClass('MainMenuRootPanel--PauseMenuMode') ||
                _cs2gcPartyMenu.FindChildTraverse('cs2gc-whatsnew') || _LocalPartiesScreenOpen()) {
                _LocalHideRecentPulls(_cs2gcPartyMenu);
                return;
            }
            if (!box) {
                box = $.CreatePanel('Panel', column, 'cs2gc-home-pulls');
                Object.assign(box.style,{width:'320px',maxWidth:'100%',flowChildren:'down',padding:'12px',
                    horizontalAlign:'right',verticalAlign:'center',marginRight:'22px',backgroundColor:'#171e25e8',
                    borderRadius:'4px'});
                box.hittest = false; box.hittestchildren = false;
                _LocalWhatsNewLabel(box,'RECENTLY UNBOXED','stratum-bold-condensed',22,'#ffffff');
                box.rows = $.CreatePanel('Panel',box,'cs2gc-home-pull-list');
                box.rows.style.flowChildren = 'down'; box.rows.style.width = '100%';
            }
            box.visible = true;
            const total = _LocalPartySetting('cs2gc_openings');
            const rows = [0,1,2,3].map(i => _LocalPartySetting('cs2gc_pull_' + i));
            const key = JSON.stringify([total,rows,MyPersonaAPI.IsInventoryValid()]);
            if (box.__cs2gcPullKey !== key) {
                box.__cs2gcPullKey = key; box.rows.RemoveAndDeleteChildren();
                let shown = 0;
                rows.forEach(row => {
                    const f = row.split('|');
                    if (f.length !== 11 || f.some((v,i) => !(i===3?/^(?:0|1)\.\d{6}$/:/^\d+$/).test(v))) return;
                    const [id,def,paint,wear,seed,st,rarity,source,sticker,music,charm] = f;
                    let imageId = '', name = '';
                    if (MyPersonaAPI.IsInventoryValid()) {
                        imageId = Number(InventoryAPI.GetItemDefinitionIndex(id)) === Number(def) ? id :
                            InventoryAPI.GetFauxItemIDFromDefAndPaintIndex(Number(def),Number(paint));
                        if (imageId) name = InventoryAPI.GetItemName(imageId);
                    }
                    if (imageId !== id) {
                        if (+sticker) name = 'Sticker #' + sticker;
                        else if (+music) name = 'Music kit #' + music;
                        else if (+charm) name = 'Charm #' + charm;
                    }
                    name = _LocalPartyPlain(name) || 'Item ' + def;
                    if (+st && name.indexOf('StatTrak') < 0) name = 'StatTrak™ ' + name;
                    const tile = $.CreatePanel('Panel',box.rows,'');
                    Object.assign(tile.style,{width:'100%',flowChildren:'right',marginTop:'6px'});
                    const image = $.CreatePanel('ItemImage',tile,'');
                    if (imageId) image.itemid = imageId;
                    Object.assign(image.style,{width:'58px',height:'44px',marginRight:'6px'});
                    const text = $.CreatePanel('Panel',tile,'');
                    Object.assign(text.style,{width:'fill-parent-flow(1)',flowChildren:'down'});
                    const colors = ['#a7b1b9','#b0c3d9','#5e98d9','#8090ff','#b580ff','#e68aea','#ff7777','#e4ae39','#d7bc68'];
                    _LocalWhatsNewLabel(text,name,'stratum-bold',15,colors[Number(rarity)] || colors[0]);
                    if (+paint) _LocalWhatsNewLabel(text,'Float '+wear,'stratum-regular',13,'#e6d1c9');
                    _LocalWhatsNewLabel(text,(+source?'Armory':'Container') + (+paint?'  ·  Seed '+seed:''),
                        'stratum-regular',13,'#b4bec8');
                    shown++;
                });
                if (!shown) _LocalWhatsNewLabel(box.rows,total==='0'?'Your next opening will appear here.':
                    total==='unavailable'?'Opening history is unavailable.':'Waiting for your inventory...','stratum-regular',14,'#aeb6c2');
            }
            GameInterfaceAPI.ConsoleCommand('exec cs2gc_openings');
        }
        function _LocalSocialTick() {
            const home = _cs2gcPartyMenu.FindChildInLayoutFile('MainMenuNavBarHome');
            _LocalRecentPulls(home);
            _LocalAutomaticPartyFollow();
        }
"""
