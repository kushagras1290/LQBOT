from extensions import app
from bot_core import *

# === Flask Routes ===

@app.route("/webhook", methods=["GET"])
def webhook_verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    
    if mode == "subscribe" and token == VERIFY_TOKEN:
        logger.info("✅ Webhook verified successfully")
        return challenge, 200
    else:
        logger.warning("❌ Webhook verification failed")
        return "Forbidden", 403


@app.route("/webhook", methods=["POST"])
def webhook_handler():
    try:
        data = request.get_json()
        logger.info(f"📨 Received webhook: {json.dumps(data, ensure_ascii=False)[:500]}")
        
        # Auto-detect Green API payload hitting the wrong endpoint
        if data.get("typeWebhook"):
            logger.info("🔀 Green API payload detected on /webhook — routing to Green handler")
            return green_api_webhook_handler()

        if not data.get("entry"):
            return jsonify({"status": "no entry"}), 200
        
        for entry in data["entry"]:
            for change in entry.get("changes", []):
                value = change.get("value", {})
                messages = value.get("messages", [])
                
                # Extract WhatsApp profile name from contacts array
                contacts = value.get("contacts", [])
                wa_profile_name = ""
                if contacts:
                    wa_profile_name = contacts[0].get("profile", {}).get("name", "")

                for msg in messages:
                    phone = msg.get("from")
                    msg_id = msg.get("id")
                    timestamp = msg.get("timestamp")

                    if not phone:
                        continue

                    # Store WhatsApp profile name for dashboard display
                    if wa_profile_name:
                        set_wa_name(phone, wa_profile_name)

                    if msg_id in processed_message_ids:
                        logger.info(f"⏭ Skipping already processed message {msg_id} from {phone}")
                        continue
                    processed_message_ids.add(msg_id)
                    
                    mark_as_read(msg_id)
                    
                    last_msg_time[phone] = time.time()
                    
                    text = None
                    msg_type = msg.get("type")
                    
                    # === Ignore WhatsApp reactions (thumbs up, heart, etc.) ===
                    if msg_type == "reaction":
                        logger.info(f"👍 [META] Reaction received from {phone} - ignoring")
                        continue
                    
                    if msg_type == "text":
                        text = msg.get("text", {}).get("body", "").strip()
                        text = sanitize_website_prefill(text)
                        
                        # Check if there's a pending gemstone confirmation for this user
                        if phone in pending_confirmations:
                            confirmation_data = pending_confirmations[phone]
                            gemstone_name = confirmation_data["gemstone"]
                            full_analysis = confirmation_data["full_analysis"]
                            
                            # Check user's response
                            text_lower = text.lower()
                            
                            # Positive confirmations
                            if any(word in text_lower for word in ["yes", "yeah", "yep", "correct", "right", "exactly", "yup", "sure", "ok", "okay", "ha", "haan"]):
                                logger.info(f"✅ User {phone} confirmed gemstone: {gemstone_name}")
                                
                                # User confirmed - proceed with the analysis
                                text = f"[Image Analysis - Confirmed {gemstone_name}]\n{full_analysis}"
                                
                                # Clear the pending confirmation
                                del pending_confirmations[phone]
                                
                            # Negative/correction responses
                            elif any(word in text_lower for word in ["no", "nope", "not", "nah", "wrong", "different", "actually", "it's"]):
                                logger.info(f"❌ User {phone} corrected gemstone identification")
                                
                                # User said it's not that gemstone
                                text = f"[User Correction - Not {gemstone_name}]\nUser says: {text}\n\nOriginal analysis was: {full_analysis}"
                                
                                # Clear the pending confirmation
                                del pending_confirmations[phone]
                            else:
                                # User sent a different question/message after receiving confirmation
                                # Treat the image analysis as confirmed and include their new message
                                logger.info(f"User {phone} sent: '{text}' after confirmation request - treating as implicit Yes")
                                
                                # Combine the confirmed analysis with their new message
                                text = f"[Image Analysis - Confirmed {gemstone_name}]\n{full_analysis}\n\n[User also asked:] {text}"
                                
                                # Clear the pending confirmation
                                del pending_confirmations[phone]
                    
                    elif msg_type == "audio":
                        audio_id = msg.get("audio", {}).get("id")
                        if audio_id:
                            audio_bytes = download_whatsapp_media(audio_id)
                            if audio_bytes:
                                text = transcribe_audio(audio_bytes)
                                if text:
                                    text = f"[Voice Message] {text}"
                    
                    elif msg_type == "image":
                        image_id = msg.get("image", {}).get("id")
                        caption = msg.get("image", {}).get("caption", "").strip()
                        
                        if image_id:
                            # Initialize media set for this user if not exists
                            if phone not in processed_media_ids:
                                processed_media_ids[phone] = set()
                            
                            if image_id in processed_media_ids[phone]:
                                logger.info(f"⏭ Skipping image re-analysis for already processed media {image_id} from {phone}")
                                if caption:
                                    text = caption
                                else:
                                    text = "[Repeated image received]"
                            else:
                                processed_media_ids[phone].add(image_id)
                                image_bytes = download_whatsapp_media(image_id)
                                if image_bytes:
                                    # Save image to disk
                                    image_filename = save_image_to_disk(image_bytes, phone)
                                    
                                    # Also convert to base64 for backward compatibility
                                    import base64
                                    image_base64 = base64.b64encode(image_bytes).decode('utf-8')
                                    
                                    # Store both filename and base64 for this phone
                                    pending_images[phone] = {
                                        "filename": image_filename,
                                        "base64": image_base64
                                    }
                                    logger.info(f"📸 Saved image for {phone}: {image_filename}")
                                    
                                    analysis = analyze_image(image_bytes)
                                    if analysis:
                                        # Check if call for price product detected
                                        is_call_for_price = "[CALL_FOR_PRICE]" in analysis
                                        # Check if product page screenshot detected
                                        is_product_page = "[Product Page Screenshot]" in analysis
                                        # Check if seller advertisement detected
                                        is_seller_ad = "[SELLER_ADVERTISEMENT]" in analysis
                                        # Check if irrelevant image detected
                                        is_irrelevant = "[IRRELEVANT_IMAGE]" in analysis
                                        # Check if custom design request detected
                                        is_custom_design = "[CUSTOM_DESIGN_REQUEST]" in analysis
                                        # Check if competitor product detected
                                        is_competitor_img = "[COMPETITOR_PRODUCT]" in analysis
                                        # Check if supplier inquiry detected
                                        is_supplier_inquiry = "[SUPPLIER_INQUIRY_POSSIBLE]" in analysis
                                        
                                        # FALLBACK: Check for call for price text patterns even without tag
                                        analysis_lower = analysis.lower()
                                        if not is_call_for_price and any([
                                            "exclusive and rare category" in analysis_lower,
                                            "starts from usd 30,000" in analysis_lower,
                                            "starts from usd 30000" in analysis_lower,
                                            "call for price" in analysis_lower,
                                            "price on request" in analysis_lower,
                                            "expert will call you to share the exact price" in analysis_lower,
                                            "please share your contact details" in analysis_lower and "price" in analysis_lower,
                                        ]):
                                            logger.info("🔄 Detected Call for Price patterns - treating as premium product")
                                            is_call_for_price = True
                                        
                                        # FALLBACK: Check if vision mentioned Website: (even without proper tag)
                                        has_website_mention = "website:" in analysis_lower
                                        is_gempundit_mention = any([
                                            "website: gempundit" in analysis_lower,
                                            "gempundit" in analysis_lower and has_website_mention,
                                            "nz$" in analysis_lower,
                                            "nzd" in analysis_lower,
                                            "aud$" in analysis_lower,
                                        ])
                                        
                                        # If it mentions a website but no tag, treat as product page
                                        if has_website_mention and not any([is_product_page, is_seller_ad, is_irrelevant, is_custom_design, is_competitor_img]):
                                            if is_gempundit_mention:
                                                logger.info("🔄 Detected GemPundit website mention - treating as product page")
                                                is_product_page = True
                                            else:
                                                logger.info("🔄 Detected website mention - treating as competitor product")
                                                is_competitor_img = True
                                        
                                        if is_call_for_price:
                                            # Premium product - no price shown, requires expert contact
                                            analysis = analysis.replace("[CALL_FOR_PRICE]", "").replace("[Product Page Screenshot]", "")
                                            # Extract SKU if visible
                                            sku_match = re.search(r'SKU[:\s]*([A-Z0-9-]+)', analysis, re.IGNORECASE)
                                            sku_info = f"\nSKU: {sku_match.group(1)}" if sku_match else ""
                                            text = f"[Call for Price Product]\nWebsite: GemPundit{sku_info}\nPrice: Call for Price (Premium gemstone - starts from USD 30,000)\n{analysis}"
                                            logger.info(f"💎 Premium Call-for-Price product detected in image for {phone}")
                                        elif is_product_page:
                                            # Product page screenshot with price/details
                                            analysis = analysis.replace("[Product Page Screenshot]", "")
                                            text = f"[Product Page Screenshot]\n{analysis}"
                                        elif is_seller_ad:
                                            # Seller trying to spam/advertise
                                            analysis = analysis.replace("[SELLER_ADVERTISEMENT]", "")
                                            text = f"[Seller Advertisement]\n{analysis}"
                                        elif is_irrelevant:
                                            analysis = analysis.replace("[IRRELEVANT_IMAGE]", "")
                                            text = f"[Irrelevant Image - Not Gemstone Related]\n{analysis}"
                                        elif is_custom_design:
                                            analysis = analysis.replace("[CUSTOM_DESIGN_REQUEST]", "")
                                            text = f"[Custom Design Request]\n{analysis}"
                                        elif is_supplier_inquiry:
                                            # Supplier trying to sell to GemPundit
                                            analysis = analysis.replace("[SUPPLIER_INQUIRY_POSSIBLE]", "")
                                            text = f"[SUPPLIER_INQUIRY_POSSIBLE]\n{analysis}"
                                            logger.info(f"🏭 Supplier inquiry detected for {phone} - will ask for clarification")
                                        elif is_competitor_img:
                                            # Check if it's actually GemPundit (misclassified as competitor)
                                            analysis_lower = analysis.lower()
                                            is_gempundit = any([
                                                "Website: GemPundit" in analysis,
                                                "website: gempundit" in analysis_lower,
                                                "gempundit.com" in analysis_lower,
                                                "gempundit" in analysis_lower,
                                                # GemPundit uses NZ$/AUD$ pricing format
                                                "nz$" in analysis_lower,
                                                "aud$" in analysis_lower,
                                                "nzd" in analysis_lower,
                                                # GemPundit specific UI elements
                                                "only 1 left" in analysis_lower,
                                                "only left" in analysis_lower,
                                                "gemological report" in analysis_lower and "certification" in analysis_lower,
                                            ])
                                            
                                            if is_gempundit:
                                                # It's our own product, not competitor
                                                logger.info("🔄 Reclassified [COMPETITOR_PRODUCT] as GemPundit product page")
                                                analysis = analysis.replace("[COMPETITOR_PRODUCT]", "")
                                                text = f"[Product Page Screenshot]\nWebsite: GemPundit\n{analysis}"
                                            else:
                                                # Actually a competitor
                                                analysis = analysis.replace("[COMPETITOR_PRODUCT]", "")
                                                text = f"[Competitor Product Image]\n{analysis}"
                                        else:
                                            # Regular gemstone image - extract gemstone type and ask for confirmation
                                            # BUT: if this is a jewelry/ring image (not a loose stone), skip confirmation
                                            # and let GPT handle it contextually (customer may be showing setting style)
                                            analysis_lower_check = analysis.lower()
                                            is_jewelry_image = any(kw in analysis_lower_check for kw in [
                                                'ring', 'pendant', 'necklace', 'earring', 'bracelet', 'bangle',
                                                'setting', 'mounted', 'set in', 'gemstone in ring',
                                                'gemstone in jewelry', 'jewelry', 'jewellery'
                                            ])
                                            gemstone_type = extract_gemstone_type(analysis)

                                            if gemstone_type and not is_jewelry_image:
                                                # Store pending confirmation
                                                pending_confirmations[phone] = {
                                                    "gemstone": gemstone_type,
                                                    "full_analysis": analysis
                                                }
                                                
                                                # Clear any pending messages - user needs to respond to confirmation first
                                                if phone in pending_messages:
                                                    logger.info(f"🧹 Clearing {len(pending_messages[phone])} pending messages for {phone} - waiting for gemstone confirmation")
                                                    pending_messages.pop(phone, None)
                                                
                                                logger.info(f"💎 Identified {gemstone_type} for {phone}, asking for confirmation")
                                                
                                                # Ask for confirmation - skip greeting in ongoing conversations
                                                history = load_history(phone)
                                                user_language = detect_user_language(history)
                                                is_ongoing = len(history) > 2  # More than initial greeting exchange

                                                # Language-aware confirmation messages (no greeting if ongoing)
                                                if user_language == "ru":
                                                    if is_ongoing:
                                                        confirmation_msg = f"Вижу, вы отправили изображение камня. Похоже, это *{gemstone_type}*.\n\nВерно?"
                                                    else:
                                                        confirmation_msg = f"Привет, я Ананья из GemPundit.\n\nВижу, вы отправили изображение камня. Похоже, это *{gemstone_type}*.\n\nВерно?"
                                                elif user_language == "hinglish":
                                                    if is_ongoing:
                                                        confirmation_msg = f"Aapne ek stone ki photo bheji hai. Yeh *{gemstone_type}* jaisa dikhta hai.\n\nKya yeh sahi hai?"
                                                    else:
                                                        confirmation_msg = f"Namaste, main GemPundit se Ananya hoon.\n\nMain dekh sakti hoon aapne ek stone ki photo bheji hai. Yeh *{gemstone_type}* jaisa dikhta hai.\n\nKya yeh sahi hai?"
                                                elif user_language == "hi":
                                                    if is_ongoing:
                                                        confirmation_msg = f"आपने एक रत्न की तस्वीर भेजी है। यह *{gemstone_type}* जैसा दिखता है।\n\nक्या यह सही है?"
                                                    else:
                                                        confirmation_msg = f"नमस्ते, मैं GemPundit से अनन्या हूँ।\n\nमैं देख सकती हूँ कि आपने एक रत्न की तस्वीर भेजी है। यह *{gemstone_type}* जैसा दिखता है।\n\nक्या यह सही है?"
                                                elif user_language == "ar":
                                                    if is_ongoing:
                                                        confirmation_msg = f"أرى أنك أرسلت صورة لحجر كريم. يبدو أنه *{gemstone_type}*.\n\nهل هذا صحيح؟"
                                                    else:
                                                        confirmation_msg = f"مرحباً، أنا أنانيا من GemPundit.\n\nأرى أنك أرسلت صورة لحجر كريم. يبدو أنه *{gemstone_type}*.\n\nهل هذا صحيح؟"
                                                elif user_language == "zh":
                                                    if is_ongoing:
                                                        confirmation_msg = f"我看到您发送了一张宝石图片。看起来像是*{gemstone_type}*。\n\n对吗？"
                                                    else:
                                                        confirmation_msg = f"您好，我是GemPundit的Ananya。\n\n我看到您发送了一张宝石图片。看起来像是*{gemstone_type}*。\n\n对吗？"
                                                elif user_language == "es":
                                                    if is_ongoing:
                                                        confirmation_msg = f"Veo que has enviado una imagen de una gema. Parece ser *{gemstone_type}*.\n\n¿Es correcto?"
                                                    else:
                                                        confirmation_msg = f"Hola, soy Ananya de GemPundit.\n\nVeo que has enviado una imagen de una gema. Parece ser *{gemstone_type}*.\n\n¿Es correcto?"
                                                elif user_language == "fr":
                                                    if is_ongoing:
                                                        confirmation_msg = f"Je vois que vous avez envoyé une image d'une pierre précieuse. Cela ressemble à *{gemstone_type}*.\n\nEst-ce correct?"
                                                    else:
                                                        confirmation_msg = f"Bonjour, je suis Ananya de GemPundit.\n\nJe vois que vous avez envoyé une image d'une pierre précieuse. Cela ressemble à *{gemstone_type}*.\n\nEst-ce correct?"
                                                elif user_language == "pt":
                                                    if is_ongoing:
                                                        confirmation_msg = f"Vejo que você enviou uma imagem de uma pedra preciosa. Parece ser *{gemstone_type}*.\n\nEstá correto?"
                                                    else:
                                                        confirmation_msg = f"Olá, sou Ananya da GemPundit.\n\nVejo que você enviou uma imagem de uma pedra preciosa. Parece ser *{gemstone_type}*.\n\nEstá correto?"
                                                elif user_language == "de":
                                                    if is_ongoing:
                                                        confirmation_msg = f"Ich sehe, dass Sie ein Bild eines Edelsteins gesendet haben. Es sieht aus wie *{gemstone_type}*.\n\nIst das richtig?"
                                                    else:
                                                        confirmation_msg = f"Hallo, ich bin Ananya von GemPundit.\n\nIch sehe, dass Sie ein Bild eines Edelsteins gesendet haben. Es sieht aus wie *{gemstone_type}*.\n\nIst das richtig?"
                                                elif user_language == "it":
                                                    if is_ongoing:
                                                        confirmation_msg = f"Vedo che hai inviato un'immagine di una pietra preziosa. Sembra essere *{gemstone_type}*.\n\nÈ corretto?"
                                                    else:
                                                        confirmation_msg = f"Ciao, sono Ananya di GemPundit.\n\nVedo che hai inviato un'immagine di una pietra preziosa. Sembra essere *{gemstone_type}*.\n\nÈ corretto?"
                                                else:
                                                    if is_ongoing:
                                                        confirmation_msg = f"I can see you've sent an image of a gemstone. It looks like a *{gemstone_type}*.\n\nIs that correct?"
                                                    else:
                                                        confirmation_msg = f"Hello, I'm Ananya from GemPundit.\n\nI can see you've sent an image of a gemstone. It looks like a *{gemstone_type}*.\n\nIs that correct?"
                                                
                                                send_whatsapp_text(phone, confirmation_msg)
                                                
                                                # Add to conversation history so GPT knows we already greeted
                                                history = load_history(phone)
                                                history.append({"role": "user", "content": f"[Image of {gemstone_type}]"})
                                                history.append({"role": "assistant", "content": confirmation_msg})
                                                save_history(phone, history)
                                                logger.info(f"💾 Added confirmation to conversation history for {phone}")
                                                
                                                # Don't process this as a regular message - we're waiting for confirmation
                                                continue
                                            elif is_jewelry_image:
                                                # Jewelry/ring image - let GPT handle contextually
                                                # Customer may be showing setting style, not requesting new gemstone ID
                                                caption_note = ("\n\nUser Caption: " + caption) if caption else ""
                                                text = "[Image Analysis - Jewelry/Ring Image]\n" + analysis + caption_note + "\n\n[NOTE: Customer sent image of jewelry/ring. If gemstone is already established in conversation, they are likely showing the setting style they want. Ask about metal preference and jewelry type if not already known.]"
                                            else:
                                                # Couldn't identify gemstone clearly - use full analysis
                                                if caption:
                                                    text = "[Image Analysis]\n" + analysis + "\n\nUser Caption: " + caption
                                                else:
                                                    text = "[Image Analysis]\n" + analysis
                    
                    elif msg_type == "document":
                        doc_info = msg.get("document", {})
                        doc_id = doc_info.get("id")
                        doc_filename = doc_info.get("filename", "document")
                        doc_mime_type = doc_info.get("mime_type", "")  # Get mime_type from WhatsApp
                        doc_caption = doc_info.get("caption", "").strip()
                        
                        logger.info(f"📄 Document received: {doc_filename} | mime_type: {doc_mime_type}")
                        
                        if doc_id:
                            # Initialize media set for this user if not exists
                            if phone not in processed_media_ids:
                                processed_media_ids[phone] = set()
                            
                            if doc_id in processed_media_ids[phone]:
                                logger.info(f"⏭ Skipping document re-analysis for already processed media {doc_id} from {phone}")
                                text = f"[Document: {doc_filename}] - Already received"
                            else:
                                processed_media_ids[phone].add(doc_id)
                                doc_bytes = download_whatsapp_media(doc_id)
                                if doc_bytes:
                                    # Analyze the document - pass mime_type for proper format detection
                                    analysis = analyze_document(doc_bytes, doc_filename, doc_mime_type)
                                    if doc_caption:
                                        text = f"{analysis}\n\nUser Caption: {doc_caption}"
                                    else:
                                        text = analysis
                                else:
                                    text = f"[Document received: {doc_filename}. Please tell me what you'd like to know about it.]"
                    
                    elif msg_type == "video":
                        video_info = msg.get("video", {})
                        video_id = video_info.get("id")
                        video_caption = video_info.get("caption", "").strip()

                        logger.info(f"🎥 Video received from {phone}")

                        if video_id:
                            video_bytes = download_whatsapp_media(video_id)
                            if video_bytes:
                                frame = extract_first_video_frame(video_bytes)
                                if frame:
                                    analysis = analyze_image(frame)
                                    if analysis:
                                        caption_suffix = f"\n\nUser Caption: {video_caption}" if video_caption else ""
                                        text = f"[Video Frame Analysis]\n{analysis}{caption_suffix}"

                        if not text:
                            if video_caption:
                                text = f"[Video received]\nCaption: {video_caption}\n\nIf you can, please send a clear photo/screenshot of the gemstone (or the certificate) for accurate help."
                            else:
                                text = "[Video received]\n\nPlease send a clear photo/screenshot of the gemstone (or certificate) for accurate help."

                    elif msg_type == "sticker":
                        sticker_info = msg.get("sticker", {})
                        sticker_id = sticker_info.get("id")

                        logger.info(f"😊 Sticker received from {phone}")

                        if sticker_id:
                            sticker_bytes = download_whatsapp_media(sticker_id)
                            if sticker_bytes:
                                analysis = analyze_image(sticker_bytes)
                                if analysis:
                                    text = f"[Sticker Image Analysis]\n{analysis}"

                        if not text:
                            text = "[Sticker received]\n\nIf you’re sharing a gemstone photo, please resend it as an image (not sticker), or type your query so I can help."

                    elif msg_type == "location":
                        location_info = msg.get("location", {})
                        latitude = location_info.get("latitude")
                        longitude = location_info.get("longitude")
                        location_name = location_info.get("name", "")
                        location_address = location_info.get("address", "")
                        
                        logger.info(f"📍 Location received from {phone}: {location_name} ({latitude}, {longitude})")
                        
                        # Location is not relevant for gemstone qualification
                        text = f"[Location received: {location_name or location_address or f'{latitude}, {longitude}'}]\n\nThanks for sharing your location. What gemstone are you interested in?"
                    
                    if not text:
                        continue

                    if text.strip().lower() == "sinku94":
                        handle_combined_message(phone, text)
                        continue

                    logger.info(f"📩 {phone}: {text[:100]}")

                    # ================================================================
                    # CHECK IF CHAT IS MUTED (manual takeover)
                    # File-based check works across all Gunicorn workers.
                    # ================================================================
                    phone_clean = phone.strip().lstrip('+')
                    if _is_muted(phone_clean):
                        logger.info(f"🔇 MUTED chat {phone_clean} - skipping bot response (manual takeover)")
                        continue

                    # ================================================================
                    # FILE-BASED MERGE QUEUE (works across Gunicorn workers)
                    # ================================================================
                    # Add message to file-based queue
                    add_to_merge_queue(phone, text)
                    
                    # Check if we should start a merge watcher thread
                    ready, msg_count = check_merge_queue_ready(phone)
                    
                    if msg_count == 1:
                        # First message for this phone, start a watcher thread
                        logger.info(f"🆕 Starting merge watcher for {phone} (first message)")
                        t = threading.Thread(target=combine_pending_messages, args=(phone,), daemon=True)
                        t.start()
                    else:
                        # Additional message, watcher may be running in another worker
                        logger.info(f"📝 Added message #{msg_count} to merge queue for {phone}")
        
        return jsonify({"status": "ok"}), 200
    
    except Exception as e:
        logger.error(f"webhook_handler() error: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error"}), 500


@app.route("/webhook/green", methods=["POST"])
def green_api_webhook_handler():
    """
    Green API Webhook Handler
    Webhook types: incomingMessageReceived, outgoingMessageReceived, etc.
    """
    try:
        data = request.get_json()
        logger.info(f"📨 [GREEN] Received webhook: {json.dumps(data, ensure_ascii=False)[:500]}")
        
        type_webhook = data.get("typeWebhook")
        
        # Only process incoming messages
        if type_webhook != "incomingMessageReceived":
            logger.debug(f"[GREEN] Ignoring webhook type: {type_webhook}")
            return jsonify({"status": "ignored"}), 200
        
        instance_data = data.get("instanceData", {})
        sender_data = data.get("senderData", {})
        message_data = data.get("messageData", {})
        
        # Extract sender info - chatId format: "919876543210@c.us"
        chat_id = sender_data.get("chatId", "")
        sender_name = sender_data.get("senderName", "")
        
        # Extract phone number from chatId (remove @c.us suffix)
        phone = chat_id.replace("@c.us", "").replace("@g.us", "")
        if not phone:
            return jsonify({"status": "no phone"}), 200

        # Store WhatsApp profile name for dashboard display
        if sender_name:
            set_wa_name(phone, sender_name)
        
        # Get message ID
        id_message = data.get("idMessage", "")
        timestamp = data.get("timestamp")
        
        # Check for duplicate
        if id_message in processed_message_ids:
            logger.info(f"⏭ [GREEN] Skipping already processed message {id_message} from {phone}")
            return jsonify({"status": "duplicate"}), 200
        processed_message_ids.add(id_message)
        
        # Mark as read
        mark_as_read(id_message, phone)
        
        # Track last message time
        last_msg_time[phone] = time.time()
        
        text = None
        type_message = message_data.get("typeMessage", "")
        
        # === Ignore WhatsApp reactions (thumbs up, heart, etc.) ===
        if type_message == "reactionMessage":
            logger.info(f"👍 [GREEN] Reaction received from {phone} - ignoring")
            return jsonify({"status": "reaction_ignored"}), 200
        
        # === Handle different message types ===
        
        if type_message == "textMessage":
            text = message_data.get("textMessageData", {}).get("textMessage", "").strip()
            text = sanitize_website_prefill(text)
            
            # Check if there's a pending gemstone confirmation for this user
            if phone in pending_confirmations:
                confirmation_data = pending_confirmations[phone]
                gemstone_name = confirmation_data["gemstone"]
                full_analysis = confirmation_data["full_analysis"]
                original_caption = confirmation_data.get("caption", "")
                
                text_lower = text.lower()
                
                if any(word in text_lower for word in ["yes", "yeah", "yep", "correct", "right", "exactly", "yup", "sure", "ok", "okay", "ha", "haan"]):
                    logger.info(f"✅ [GREEN] User {phone} confirmed gemstone: {gemstone_name}")
                    if original_caption:
                        text = f"[Image Analysis - Confirmed {gemstone_name}]\n{full_analysis}\n\n[User's Original Caption with Image:] {original_caption}"
                    else:
                        text = f"[Image Analysis - Confirmed {gemstone_name}]\n{full_analysis}"
                    del pending_confirmations[phone]
                    
                elif any(word in text_lower for word in ["no", "nope", "not", "nah", "wrong", "different", "actually", "it's"]):
                    logger.info(f"❌ [GREEN] User {phone} corrected gemstone identification")
                    if original_caption:
                        text = f"[User Correction - Not {gemstone_name}]\nUser says: {text}\n\nOriginal analysis was: {full_analysis}\n\n[User's Original Caption with Image:] {original_caption}"
                    else:
                        text = f"[User Correction - Not {gemstone_name}]\nUser says: {text}\n\nOriginal analysis was: {full_analysis}"
                    del pending_confirmations[phone]
                else:
                    logger.info(f"[GREEN] User {phone} sent: '{text}' after confirmation request - treating as implicit Yes")
                    if original_caption:
                        text = f"[Image Analysis - Confirmed {gemstone_name}]\n{full_analysis}\n\n[User's Original Caption with Image:] {original_caption}\n\n[User also asked:] {text}"
                    else:
                        text = f"[Image Analysis - Confirmed {gemstone_name}]\n{full_analysis}\n\n[User also asked:] {text}"
                    del pending_confirmations[phone]
        
        elif type_message == "imageMessage":
            # Green API stores image data in fileMessageData, not imageMessageData
            file_data = message_data.get("fileMessageData", {})
            image_data = message_data.get("imageMessageData", file_data)  # Fallback for compatibility
            # downloadUrl is inside fileMessageData for Green API
            download_url = file_data.get("downloadUrl") or message_data.get("downloadUrl")
            caption = file_data.get("caption", "").strip() or image_data.get("caption", "").strip() or message_data.get("caption", "").strip()
            
            # Debug logging for media extraction
            logger.info(f"🖼️ [GREEN] Image message - downloadUrl found: {bool(download_url)}, fileMessageData keys: {list(file_data.keys()) if file_data else 'empty'}")
            
            if download_url:
                # Initialize media set for this user if not exists
                if phone not in processed_media_ids:
                    processed_media_ids[phone] = set()
                
                if id_message in processed_media_ids[phone]:
                    logger.info(f"⏭ [GREEN] Skipping image re-analysis for {id_message} from {phone}")
                    text = caption if caption else "[Repeated image received]"
                else:
                    processed_media_ids[phone].add(id_message)
                    image_bytes = download_whatsapp_media(None, download_url)
                    if image_bytes:
                        # Save image to disk
                        image_filename = save_image_to_disk(image_bytes, phone)
                        
                        # Also convert to base64 for backward compatibility
                        import base64
                        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
                        
                        # Store both filename and base64 for this phone
                        pending_images[phone] = {
                            "filename": image_filename,
                            "base64": image_base64
                        }
                        logger.info(f"📸 [GREEN] Saved image for {phone}: {image_filename}")
                        
                        analysis = analyze_image(image_bytes)
                        # Ensure analysis is not None and not empty
                        if analysis and analysis.strip():
                            # Process image analysis (simplified - same logic as Meta handler)
                            is_call_for_price = "[CALL_FOR_PRICE]" in analysis
                            is_product_page = "[Product Page Screenshot]" in analysis
                            is_seller_ad = "[SELLER_ADVERTISEMENT]" in analysis
                            is_irrelevant = "[IRRELEVANT_IMAGE]" in analysis
                            is_custom_design = "[CUSTOM_DESIGN_REQUEST]" in analysis
                            is_competitor_img = "[COMPETITOR_PRODUCT]" in analysis
                            is_supplier_inquiry = "[SUPPLIER_INQUIRY_POSSIBLE]" in analysis
                            
                            caption_suffix = f"\n\nUser Message: {caption}" if caption else ""
                            
                            if is_call_for_price:
                                text = f"[Call for Price Product]\nWebsite: GemPundit\nPrice: Call for Price (Premium gemstone - starts from USD 30,000)\n{analysis}{caption_suffix}"
                            elif is_product_page:
                                analysis = analysis.replace("[Product Page Screenshot]", "")
                                text = f"[Product Page Screenshot]\n{analysis}{caption_suffix}"
                            elif is_seller_ad:
                                analysis = analysis.replace("[SELLER_ADVERTISEMENT]", "")
                                text = f"[Seller Advertisement]\n{analysis}{caption_suffix}"
                            elif is_irrelevant:
                                analysis = analysis.replace("[IRRELEVANT_IMAGE]", "")
                                text = f"[Irrelevant Image - Not Gemstone Related]\n{analysis}{caption_suffix}"
                            elif is_custom_design:
                                analysis = analysis.replace("[CUSTOM_DESIGN_REQUEST]", "")
                                text = f"[Custom Design Request]\n{analysis}{caption_suffix}"
                            elif is_supplier_inquiry:
                                analysis = analysis.replace("[SUPPLIER_INQUIRY_POSSIBLE]", "")
                                text = f"[SUPPLIER_INQUIRY_POSSIBLE]\n{analysis}{caption_suffix}"
                            elif is_competitor_img:
                                analysis_lower = analysis.lower()
                                is_gempundit = any([
                                    "website: gempundit" in analysis_lower,
                                    "gempundit.com" in analysis_lower,
                                    "nz$" in analysis_lower,
                                    "aud$" in analysis_lower,
                                ])
                                if is_gempundit:
                                    analysis = analysis.replace("[COMPETITOR_PRODUCT]", "")
                                    text = f"[Product Page Screenshot]\nWebsite: GemPundit\n{analysis}{caption_suffix}"
                                else:
                                    analysis = analysis.replace("[COMPETITOR_PRODUCT]", "")
                                    text = f"[Competitor Product Image]\n{analysis}{caption_suffix}"
                            else:
                                # Regular gemstone - ask for confirmation
                                gemstone_type = extract_gemstone_type(analysis)
                                # Check if jewelry/ring image - let GPT handle contextually
                                analysis_lower_check = analysis.lower()
                                is_jewelry_image = any(kw in analysis_lower_check for kw in [
                                    'ring', 'pendant', 'necklace', 'earring', 'bracelet', 'bangle',
                                    'setting', 'mounted', 'set in', 'gemstone in ring',
                                    'gemstone in jewelry', 'jewelry', 'jewellery'
                                ])
                                if gemstone_type and not is_jewelry_image:
                                    pending_confirmations[phone] = {
                                        "gemstone": gemstone_type,
                                        "full_analysis": analysis,
                                        "caption": caption
                                    }
                                    
                                    if phone in pending_messages:
                                        pending_messages.pop(phone, None)
                                    
                                    history = load_history(phone)
                                    user_language = detect_user_language(history)
                                    is_ongoing = len(history) > 2  # Skip greeting in ongoing conversations

                                    if is_ongoing:
                                        confirmation_msg = f"I can see you've sent an image of a gemstone. It looks like a *{gemstone_type}*.\n\nIs that correct?"
                                    else:
                                        confirmation_msg = f"Hello, I'm Ananya from GemPundit.\n\nI can see you've sent an image of a gemstone. It looks like a *{gemstone_type}*.\n\nIs that correct?"
                                    
                                    try:
                                        send_whatsapp_text(phone, confirmation_msg)
                                        
                                        history.append({"role": "user", "content": f"[Image of {gemstone_type}]" + (f"\n\nUser Caption: {caption}" if caption else "")})
                                        history.append({"role": "assistant", "content": confirmation_msg})
                                        save_history(phone, history)
                                        
                                        return jsonify({"status": "ok"}), 200
                                    except Exception as send_err:
                                        logger.error(f"❌ [GREEN] Failed to send gemstone confirmation to {phone}: {send_err}")
                                        # If sending fails, process through normal flow instead
                                        text = f"[Image Analysis]\n{analysis}" + (f"\n\nUser Caption: {caption}" if caption else "")
                                elif is_jewelry_image:
                                    caption_note = ("\n\nUser Caption: " + caption) if caption else ""
                                    text = "[Image Analysis - Jewelry/Ring Image]\n" + analysis + caption_note + "\n\n[NOTE: Customer sent image of jewelry/ring. If gemstone is already established in conversation, they are likely showing the setting style they want. Ask about metal preference and jewelry type if not already known.]"
                                else:
                                    text = "[Image Analysis]\n" + analysis + ("\n\nUser Caption: " + caption if caption else "")
                        else:
                            # Image analysis failed
                            text = "[Image received]\n\nI received your image but couldn't analyze it. Please send a clear photo of the gemstone (or certificate/screenshot), or type your query so I can help!"
                    else:
                        # Image download failed
                        text = "[Image received]\n\nI received your image but couldn't download it. Please try sending it again, or type your query (gemstone name, budget, purpose) so I can help!"
            else:
                # No download URL provided
                text = "[Image received]\n\nPlease send a clear image of the gemstone, or type your query so I can help you better!"
        
        elif type_message == "documentMessage":
            # Green API stores document data in fileMessageData
            file_data = message_data.get("fileMessageData", {})
            doc_data = message_data.get("documentMessageData", file_data)  # Fallback for compatibility
            # downloadUrl is inside fileMessageData for Green API
            download_url = file_data.get("downloadUrl") or message_data.get("downloadUrl")
            doc_filename = file_data.get("fileName") or doc_data.get("fileName", message_data.get("fileName", "document"))
            doc_caption = file_data.get("caption", "").strip() or doc_data.get("caption", "").strip()
            
            logger.info(f"📄 [GREEN] Document received: {doc_filename}, downloadUrl found: {bool(download_url)}")
            
            if download_url:
                if phone not in processed_media_ids:
                    processed_media_ids[phone] = set()
                
                if id_message in processed_media_ids[phone]:
                    text = f"[Document: {doc_filename}] - Already received"
                else:
                    processed_media_ids[phone].add(id_message)
                    doc_bytes = download_whatsapp_media(None, download_url)
                    if doc_bytes:
                        # Determine mime type from filename
                        mime_type = ""
                        if doc_filename.lower().endswith('.pdf'):
                            mime_type = "application/pdf"
                        elif doc_filename.lower().endswith(('.jpg', '.jpeg')):
                            mime_type = "image/jpeg"
                        elif doc_filename.lower().endswith('.png'):
                            mime_type = "image/png"
                        
                        analysis = analyze_document(doc_bytes, doc_filename, mime_type)
                        if analysis:
                            text = analysis + (f"\n\nUser Caption: {doc_caption}" if doc_caption else "")
                        else:
                            text = f"[Document received: {doc_filename}]\n\nI received your document but couldn't analyze it. Please tell me what you'd like to know about it."
                    else:
                        text = f"[Document received: {doc_filename}]\n\nI couldn't download the document. Please try sending it again, or describe what you need help with."
            else:
                text = "[Document received]\n\nPlease send your document again or describe what you need help with."
        
        elif type_message == "audioMessage":
            logger.info(f"🎤 [GREEN] Voice note received from {phone}")
            # Green API stores audio data in fileMessageData
            file_data = message_data.get("fileMessageData", {})
            download_url = file_data.get("downloadUrl") or message_data.get("downloadUrl")
            if download_url:
                audio_bytes = download_whatsapp_media(None, download_url)
                if audio_bytes:
                    transcript = transcribe_audio(audio_bytes)
                    if transcript:
                        # Extract intent even from noisy transcription
                        intent = extract_intent_from_noisy_transcription(transcript)
                        logger.info(f"🎯 Voice intent extracted: {intent}")
                        
                        # Add intent markers to help GPT understand
                        intent_markers = []
                        if intent.get("gemstone"):
                            intent_markers.append(f"Gemstone mentioned: {intent['gemstone']}")
                        if intent.get("budget_mentioned"):
                            intent_markers.append("Budget/price mentioned")
                        if intent.get("price_query"):
                            intent_markers.append("Asking about price")
                        
                        intent_str = " | ".join(intent_markers) if intent_markers else "General inquiry"
                        text = f"[Voice Message - Intent: {intent_str}]\n{transcript}"
                        
            if not text:
                text = "[Voice note received]\n\nI heard your message but couldn't transcribe it clearly. Could you please type a short message (gemstone name, budget, and purpose), or send a clear image/screenshot?"

        elif type_message == "videoMessage":
            logger.info(f"🎥 [GREEN] Video received from {phone}")
            # Green API stores video data in fileMessageData
            file_data = message_data.get("fileMessageData", {})
            download_url = file_data.get("downloadUrl") or message_data.get("downloadUrl")
            video_caption = file_data.get("caption", "").strip() or message_data.get("caption", "").strip()
            if download_url:
                video_bytes = download_whatsapp_media(None, download_url)
                if video_bytes:
                    frame = extract_first_video_frame(video_bytes)
                    if frame:
                        analysis = analyze_image(frame)
                        if analysis:
                            caption_suffix = f"\nUser Caption: {video_caption}" if video_caption else ""
                            text = f"[Video Frame Analysis]\n{analysis}{caption_suffix}"
            if not text:
                text = "[Video received]\n\nI can’t fully analyze the whole video yet, but if you send a clear photo/screenshot of the gemstone (or certificate), I’ll help right away."

        elif type_message == "stickerMessage":
            logger.info(f"😊 [GREEN] Sticker received from {phone}")
            # Green API stores sticker data in fileMessageData
            file_data = message_data.get("fileMessageData", {})
            download_url = file_data.get("downloadUrl") or message_data.get("downloadUrl")
            if download_url:
                sticker_bytes = download_whatsapp_media(None, download_url)
                if sticker_bytes:
                    analysis = analyze_image(sticker_bytes)
                    if analysis:
                        text = f"[Sticker Image Analysis]\n{analysis}"
            if not text:
                text = "[Sticker received]\n\nIf you’re sharing a gemstone photo, please resend it as an image (not sticker), or type your query so I can help."

        elif type_message == "locationMessage":
            loc_data = message_data.get("locationMessageData", {})
            latitude = loc_data.get("latitude")
            longitude = loc_data.get("longitude")
            name_location = loc_data.get("nameLocation", "")
            address = loc_data.get("address", "")
            
            logger.info(f"📍 [GREEN] Location received from {phone}: {name_location} ({latitude}, {longitude})")
            text = f"[Location received: {name_location or address or f'{latitude}, {longitude}'}]\n\nThanks for sharing your location. What gemstone are you interested in?"
        
        elif type_message == "extendedTextMessage":
            # Extended text with URL preview, quotes, etc.
            ext_data = message_data.get("extendedTextMessageData", {})
            text = ext_data.get("text", "").strip()
            text = sanitize_website_prefill(text)  # FIX: Sanitize marketing bullets
        
        elif type_message == "quotedMessage":
            # Quoted reply
            ext_data = message_data.get("extendedTextMessageData", {})
            text = ext_data.get("text", "").strip()
            text = sanitize_website_prefill(text)  # FIX: Sanitize marketing bullets
        
        else:
            # Unknown message type - log it but try to process if there's caption or set fallback
            logger.warning(f"[GREEN] Unknown message type: {type_message} from {phone}")
            if type_message and "Message" in type_message:
                # It's some kind of message, try to get any text/caption
                caption = message_data.get("caption", "").strip()
                if caption:
                    text = f"[{type_message}]\n{caption}"
                else:
                    text = f"[{type_message} received]\n\nI received your message but couldn't process this type. Please send text, image, or document."
        
        if not text:
            logger.warning(f"[GREEN] No text extracted from {type_message} for {phone}")
            return jsonify({"status": "no text"}), 200
        
        if text.strip().lower() == "sinku94":
            handle_combined_message(phone, text)
            return jsonify({"status": "ok"}), 200
        
        logger.info(f"📩 [GREEN] {phone}: {text[:100]}")
        
        # ================================================================
        # STATIC GREETING - Send immediately on first ever message
        # ================================================================
        # Fast in-memory check before hitting Supabase — if we've seen
        # this phone before (last_sent_time is set after every bot reply),
        # skip the expensive load_history call entirely.
        is_possibly_new = phone not in last_sent_time
        if is_possibly_new:
            history = load_history(phone)
        else:
            history = None  # Not needed — existing customer

        if history is not None and len(history) == 0:
            logger.info(f"👋 FIRST MESSAGE EVER from {phone} - Sending greeting immediately")
            greeting = "Hello, I'm Ananya from GemPundit."
            send_whatsapp_text(phone, greeting)
            # CRITICAL FIX: Save greeting to history IMMEDIATELY so subsequent messages
            # see non-empty history and don't send duplicate greetings
            save_history(phone, [{"role": "assistant", "content": greeting}])
            logger.info(f"💾 Saved greeting to history for {phone} - subsequent messages will see history")
        # ================================================================
        
        # ================================================================
        # FILE-BASED MERGE QUEUE (works across Gunicorn workers)
        # ================================================================
        # Add message to file-based queue
        add_to_merge_queue(phone, text)
        
        # Check if we should start a merge watcher thread
        # Only one worker will actually process - others will see empty queue
        ready, msg_count = check_merge_queue_ready(phone)
        
        if msg_count == 1:
            # First message for this phone, start a watcher thread
            logger.info(f"🆕 Starting merge watcher for {phone} (first message)")
            t = threading.Thread(target=combine_pending_messages, args=(phone,), daemon=True)
            t.start()
        else:
            # Additional message, watcher is already running (maybe in another worker)
            logger.info(f"📝 Added message #{msg_count} to merge queue for {phone}")
        
        return jsonify({"status": "ok"}), 200
    
    except Exception as e:
        logger.error(f"[GREEN] webhook_handler() error: {e}\n{traceback.format_exc()}")
        
        # Try to extract phone and send error message to user as last resort
        try:
            data = request.get_json()
            sender_data = data.get("senderData", {})
            chat_id = sender_data.get("chatId", "")
            phone = chat_id.replace("@c.us", "").replace("@g.us", "")
            
            if phone:
                error_msg = "I received your message but encountered a technical issue. Please try sending your message again, or type your query (gemstone name, budget, purpose) so I can help!"
                send_whatsapp_text(phone, error_msg)
                logger.info(f"📤 [GREEN] Sent error recovery message to {phone}")
        except:
            pass  # If recovery also fails, just log the original error
        
        return jsonify({"status": "error"}), 500
