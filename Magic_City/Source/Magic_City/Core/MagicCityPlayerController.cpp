#include "Core/MagicCityPlayerController.h"
#include "Characters/MagicCityCharacterBase.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"

#if WITH_EDITOR
#include "Animation/AnimSequence.h"
#include "Animation/AnimData/IAnimationDataController.h"
#include "Animation/AnimData/IAnimationDataModel.h"
#include "UObject/SavePackage.h"
#endif

AMagicCityPlayerController::AMagicCityPlayerController()
{
}

void AMagicCityPlayerController::BeginPlay()
{
	Super::BeginPlay();

	BuildDefaultInputContextIfNeeded();

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
		ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
	{
		if (OnFootMappingContext)
		{
			Subsystem->AddMappingContext(OnFootMappingContext, 0);
		}
	}
}

void AMagicCityPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);

	TimeSinceLastLookInput += DeltaTime;

	// GTA-style gentle camera follow behind character when moving and not actively looking with mouse
	if (TimeSinceLastLookInput > 0.4f)
	{
		if (const AMagicCityCharacterBase* Char = Cast<AMagicCityCharacterBase>(GetPawn()))
		{
			const FVector Vel2D(Char->GetVelocity().X, Char->GetVelocity().Y, 0.0f);
			if (Vel2D.SizeSquared() > 400.0f) // > 20 cm/s
			{
				const FRotator CurrentRot = GetControlRotation();
				const float TargetYaw = Vel2D.Rotation().Yaw;
				const FRotator TargetRot(CurrentRot.Pitch, TargetYaw, CurrentRot.Roll);
				SetControlRotation(FMath::RInterpTo(CurrentRot, TargetRot, DeltaTime, 1.8f));
			}
		}
	}
}

void AMagicCityPlayerController::BuildDefaultInputContextIfNeeded()
{
	if (OnFootMappingContext && MoveAction && LookAction && JumpAction && SprintAction && CrouchAction)
	{
		return;
	}

	OnFootMappingContext = NewObject<UInputMappingContext>(this, TEXT("IMC_OnFoot_Runtime"));

	// Move (Axis2D)
	MoveAction = NewObject<UInputAction>(this, TEXT("IA_Move_Runtime"));
	MoveAction->ValueType = EInputActionValueType::Axis2D;

	{
		// W (+Y)
		FEnhancedActionKeyMapping& MapW = OnFootMappingContext->MapKey(MoveAction, EKeys::W);
		UInputModifierSwizzleAxis* SwizzleW = NewObject<UInputModifierSwizzleAxis>(this);
		SwizzleW->Order = EInputAxisSwizzle::YXZ;
		MapW.Modifiers.Add(SwizzleW);

		// S (-Y)
		FEnhancedActionKeyMapping& MapS = OnFootMappingContext->MapKey(MoveAction, EKeys::S);
		UInputModifierSwizzleAxis* SwizzleS = NewObject<UInputModifierSwizzleAxis>(this);
		SwizzleS->Order = EInputAxisSwizzle::YXZ;
		UInputModifierNegate* NegateS = NewObject<UInputModifierNegate>(this);
		MapS.Modifiers.Add(SwizzleS);
		MapS.Modifiers.Add(NegateS);

		// D (+X)
		OnFootMappingContext->MapKey(MoveAction, EKeys::D);

		// A (-X)
		FEnhancedActionKeyMapping& MapA = OnFootMappingContext->MapKey(MoveAction, EKeys::A);
		MapA.Modifiers.Add(NewObject<UInputModifierNegate>(this));

		// Gamepad Left Thumbstick (Radial DeadZone prevents rest drift; +Y = Up/Forward, -Y = Down/Backward)
		FEnhancedActionKeyMapping& MapLeftStick = OnFootMappingContext->MapKey(MoveAction, EKeys::Gamepad_Left2D);
		UInputModifierDeadZone* LeftDeadZone = NewObject<UInputModifierDeadZone>(this);
		LeftDeadZone->LowerThreshold = 0.22f;
		LeftDeadZone->UpperThreshold = 1.0f;
		LeftDeadZone->Type = EDeadZoneType::Radial;
		MapLeftStick.Modifiers.Add(LeftDeadZone);
	}

	// Look (Axis2D - Mouse XY + Gamepad Right Thumbstick)
	LookAction = NewObject<UInputAction>(this, TEXT("IA_Look_Runtime"));
	LookAction->ValueType = EInputActionValueType::Axis2D;
	{
		FEnhancedActionKeyMapping& MapMouse = OnFootMappingContext->MapKey(LookAction, EKeys::Mouse2D);
		UInputModifierNegate* NegateY = NewObject<UInputModifierNegate>(this);
		NegateY->bX = false;
		NegateY->bY = true;
		NegateY->bZ = false;
		MapMouse.Modifiers.Add(NegateY);

		FEnhancedActionKeyMapping& MapStick = OnFootMappingContext->MapKey(LookAction, EKeys::Gamepad_Right2D);
		UInputModifierDeadZone* StickDeadZone = NewObject<UInputModifierDeadZone>(this);
		StickDeadZone->LowerThreshold = 0.22f;
		StickDeadZone->UpperThreshold = 1.0f;
		StickDeadZone->Type = EDeadZoneType::Radial;
		// UE's default InputPitchScale is -2.5; negative Y scalar ensures pushing Right Stick UP looks UP (non-inverted)
		UInputModifierScalar* StickScale = NewObject<UInputModifierScalar>(this);
		StickScale->Scalar = FVector(1.0, -0.8, 1.0);
		MapStick.Modifiers.Add(StickDeadZone);
		MapStick.Modifiers.Add(StickScale);
	}

	// Jump (Bool - GTA 5: X / Square)
	JumpAction = NewObject<UInputAction>(this, TEXT("IA_Jump_Runtime"));
	JumpAction->ValueType = EInputActionValueType::Boolean;
	OnFootMappingContext->MapKey(JumpAction, EKeys::SpaceBar);
	OnFootMappingContext->MapKey(JumpAction, EKeys::Gamepad_FaceButton_Left);

	// Sprint (Bool - Hold - GTA 5: A / Cross)
	SprintAction = NewObject<UInputAction>(this, TEXT("IA_Sprint_Runtime"));
	SprintAction->ValueType = EInputActionValueType::Boolean;
	OnFootMappingContext->MapKey(SprintAction, EKeys::LeftShift);
	OnFootMappingContext->MapKey(SprintAction, EKeys::Gamepad_FaceButton_Bottom);

	// Crouch / Stealth (Bool - Toggle - GTA 5: L3 / Left Stick Click)
	CrouchAction = NewObject<UInputAction>(this, TEXT("IA_Crouch_Runtime"));
	CrouchAction->ValueType = EInputActionValueType::Boolean;
	OnFootMappingContext->MapKey(CrouchAction, EKeys::C);
	OnFootMappingContext->MapKey(CrouchAction, EKeys::Gamepad_LeftThumbstick);
}

void AMagicCityPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();

	BuildDefaultInputContextIfNeeded();

	if (UEnhancedInputComponent* EnhancedInput = Cast<UEnhancedInputComponent>(InputComponent))
	{
		if (MoveAction)
		{
			EnhancedInput->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AMagicCityPlayerController::HandleMove);
		}
		if (LookAction)
		{
			EnhancedInput->BindAction(LookAction, ETriggerEvent::Triggered, this, &AMagicCityPlayerController::HandleLook);
		}
		if (JumpAction)
		{
			EnhancedInput->BindAction(JumpAction, ETriggerEvent::Started, this, &AMagicCityPlayerController::HandleJumpStarted);
			EnhancedInput->BindAction(JumpAction, ETriggerEvent::Completed, this, &AMagicCityPlayerController::HandleJumpStopped);
		}
		if (SprintAction)
		{
			EnhancedInput->BindAction(SprintAction, ETriggerEvent::Started, this, &AMagicCityPlayerController::HandleSprintStarted);
			EnhancedInput->BindAction(SprintAction, ETriggerEvent::Completed, this, &AMagicCityPlayerController::HandleSprintStopped);
		}
		if (CrouchAction)
		{
			EnhancedInput->BindAction(CrouchAction, ETriggerEvent::Started, this, &AMagicCityPlayerController::HandleCrouchPressed);
		}
	}
}

void AMagicCityPlayerController::HandleMove(const FInputActionValue& Value)
{
	if (AMagicCityCharacterBase* Char = Cast<AMagicCityCharacterBase>(GetPawn()))
	{
		Char->Move(Value);
	}
}

void AMagicCityPlayerController::HandleLook(const FInputActionValue& Value)
{
	TimeSinceLastLookInput = 0.0f;
	if (AMagicCityCharacterBase* Char = Cast<AMagicCityCharacterBase>(GetPawn()))
	{
		Char->Look(Value);
	}
}

void AMagicCityPlayerController::HandleJumpStarted()
{
	if (AMagicCityCharacterBase* Char = Cast<AMagicCityCharacterBase>(GetPawn()))
	{
		if (!Char->GetCharacterMovement() || Char->GetCharacterMovement()->IsFalling())
		{
			return;
		}
		Char->Jump();
	}
}

void AMagicCityPlayerController::HandleJumpStopped()
{
	if (AMagicCityCharacterBase* Char = Cast<AMagicCityCharacterBase>(GetPawn()))
	{
		Char->StopJumping();
	}
}

void AMagicCityPlayerController::HandleSprintStarted()
{
	if (AMagicCityCharacterBase* Char = Cast<AMagicCityCharacterBase>(GetPawn()))
	{
		Char->SetSprinting(true);
	}
}

void AMagicCityPlayerController::HandleSprintStopped()
{
	if (AMagicCityCharacterBase* Char = Cast<AMagicCityCharacterBase>(GetPawn()))
	{
		Char->SetSprinting(false);
	}
}

void AMagicCityPlayerController::HandleCrouchPressed()
{
	if (AMagicCityCharacterBase* Char = Cast<AMagicCityCharacterBase>(GetPawn()))
	{
		Char->ToggleCrouch();
	}
}

void AMagicCityPlayerController::DumpAnimInfo()
{
	if (const AMagicCityCharacterBase* Char = Cast<AMagicCityCharacterBase>(GetPawn()))
	{
		const UCharacterMovementComponent* MoveComp = Char->GetCharacterMovement();
		const FVector Vel = Char->GetVelocity();
		const float Speed2D = FVector(Vel.X, Vel.Y, 0.0f).Size();
		UE_LOG(LogTemp, Warning,
			TEXT("[DumpAnimInfo] Pawn=%s | Speed2D=%.1f | MaxWalkSpeed=%.1f | MaxAccel=%.1f | Accel2D=%.1f | IsFalling=%d | Sprint=%d"),
			*Char->GetName(),
			Speed2D,
			MoveComp ? MoveComp->MaxWalkSpeed : 0.0f,
			MoveComp ? MoveComp->MaxAcceleration : 0.0f,
			MoveComp ? MoveComp->GetCurrentAcceleration().Size2D() : 0.0f,
			(MoveComp && MoveComp->IsFalling()) ? 1 : 0,
			Char->GetIsSprinting() ? 1 : 0);
	}
}

void AMagicCityPlayerController::StripHipsRootMotion()
{
#if WITH_EDITOR
	const TArray<FString> AnimPaths = {
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Start_Walk_Anim.A_Marcus_Start_Walk_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Walk_Anim.A_Marcus_Walk_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Run_Anim.A_Marcus_Run_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Stop_Walk_Anim.A_Marcus_Stop_Walk_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Strafe_L_Anim.A_Marcus_Strafe_L_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Strafe_R_Anim.A_Marcus_Strafe_R_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Jump_Anim.A_Marcus_Jump_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Running_Jump_Anim.A_Marcus_Running_Jump_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Crouch_Idle_Anim.A_Marcus_Crouch_Idle_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Crouch_Walk_Anim.A_Marcus_Crouch_Walk_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Crouched_Walking_Anim.A_Marcus_Crouched_Walking_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Crouched_Sneaking_Left_Anim.A_Marcus_Crouched_Sneaking_Left_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Crouch_To_Stand_Anim.A_Marcus_Crouch_To_Stand_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Crouched_To_Standing_Anim.A_Marcus_Crouched_To_Standing_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Crouched_To_Sprinting_Anim.A_Marcus_Crouched_To_Sprinting_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Crouch_Turn_L90_Anim.A_Marcus_Crouch_Turn_L90_Anim"),
		TEXT("/Game/Assets/Characters/Marcus/Animations/A_Marcus_Crouch_Turn_R90_Anim.A_Marcus_Crouch_Turn_R90_Anim"),
	};

	for (const FString& Path : AnimPaths)
	{
		UAnimSequence* Anim = LoadObject<UAnimSequence>(nullptr, *Path);
		if (!Anim)
		{
			UE_LOG(LogTemp, Warning, TEXT("[StripHips] Could not load %s"), *Path);
			continue;
		}

		IAnimationDataModel* Model = Anim->GetDataModel();
		if (!Model)
		{
			UE_LOG(LogTemp, Warning, TEXT("[StripHips] No DataModel on %s"), *Path);
			continue;
		}

		FName HipsName = FName(TEXT("Hips"));
		TArray<FTransform> Transforms;
		Model->GetBoneTrackTransforms(HipsName, Transforms);
		if (Transforms.Num() == 0)
		{
			HipsName = FName(TEXT("mixamorig:Hips"));
			Model->GetBoneTrackTransforms(HipsName, Transforms);
		}
		if (Transforms.Num() == 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[StripHips] Hips track not found in %s"), *Path);
			continue;
		}

		const FVector T0 = Transforms[0].GetTranslation();
		const FVector TLast = Transforms.Last().GetTranslation();

		// Identify vertical axis (~95cm height at frame 0) vs horizontal axes (near 0 at frame 0)
		const bool bKeepX = FMath::Abs(T0.X) > 50.0;
		const bool bKeepY = FMath::Abs(T0.Y) > 50.0;
		const bool bKeepZ = FMath::Abs(T0.Z) > 50.0;

		TArray<FVector> Positions;
		TArray<FQuat> Rotations;
		TArray<FVector> Scales;
		Positions.Reserve(Transforms.Num());
		Rotations.Reserve(Transforms.Num());
		Scales.Reserve(Transforms.Num());

		const bool bIsRunningJump = Anim->GetName().Contains(TEXT("Running_Jump"));
		for (const FTransform& XF : Transforms)
		{
			const FVector P = XF.GetTranslation();
			const float VertY = bKeepY ? (bIsRunningJump ? FMath::Lerp(T0.Y, P.Y, 0.35f) : P.Y) : T0.Y;
			Positions.Add(FVector(
				bKeepX ? P.X : T0.X,
				VertY,
				bKeepZ ? P.Z : T0.Z
			));
			Rotations.Add(XF.GetRotation());
			Scales.Add(XF.GetScale3D());
		}

		IAnimationDataController& Controller = Anim->GetController();
		Controller.OpenBracket(FText::FromString(TEXT("Lock Hips Horizontal Translation")));
		Controller.SetBoneTrackKeys(HipsName, Positions, Rotations, Scales);
		Controller.CloseBracket();

		Anim->bEnableRootMotion = false;
		Anim->bForceRootLock = true;
		Anim->MarkPackageDirty();

		UPackage* Pkg = Anim->GetOutermost();
		const FString PkgFilename = FPackageName::LongPackageNameToFilename(Pkg->GetName(), FPackageName::GetAssetPackageExtension());
		FSavePackageArgs SaveArgs;
		SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
		UPackage::SavePackage(Pkg, Anim, *PkgFilename, SaveArgs);

		UE_LOG(LogTemp, Warning,
			TEXT("[StripHips] %s (%s): %d frames | T0=(%.1f,%.1f,%.1f) -> TLast=(%.1f,%.1f,%.1f) | KeptVertical=(%d,%d,%d)"),
			*Anim->GetName(), *HipsName.ToString(), Transforms.Num(),
			T0.X, T0.Y, T0.Z, TLast.X, TLast.Y, TLast.Z,
			bKeepX ? 1 : 0, bKeepY ? 1 : 0, bKeepZ ? 1 : 0);
	}
#endif
}
